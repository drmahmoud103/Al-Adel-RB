# -*- coding: utf-8 -*-
from __future__ import division

from Components.Converter.Converter import Converter
from Components.Element import cached
from enigma import eServiceCenter, iPlayableService, iPlayableServicePtr, eTimer


class AlAdelSignalPro(Converter):
    SNR_PCT = 0
    SNR_DB = 1
    AGC_PCT = 2
    BER_TEXT = 3
    LOCK_TEXT = 4
    FREQ_INFO = 5
    MOD_INFO = 6
    SERVICE_INFO = 7
    PID_INFO = 8
    STREAM_INFO = 9
    SUMMARY_TEXT = 10

    def __init__(self, type):
        Converter.__init__(self, type)
        t = (type or "").strip()
        mapping = {
            "SnrPct": self.SNR_PCT,
            "SnrDb": self.SNR_DB,
            "AgcPct": self.AGC_PCT,
            "BerText": self.BER_TEXT,
            "LockText": self.LOCK_TEXT,
            "FreqInfo": self.FREQ_INFO,
            "ModInfo": self.MOD_INFO,
            "ServiceInfo": self.SERVICE_INFO,
            "PidInfo": self.PID_INFO,
            "StreamInfo": self.STREAM_INFO,
            "SummaryText": self.SUMMARY_TEXT,
        }
        self.type = mapping.get(t, self.SUMMARY_TEXT)
        self._timer = eTimer()
        try:
            self._timer.callback.append(self._on_tick)
        except Exception:
            pass
        self._timer.start(600, False)

    def _on_tick(self):
        downstream = getattr(self, "downstream_elements", None)
        if downstream is not None and hasattr(downstream, "changed"):
            try:
                downstream.changed((self.CHANGED_ALL,))
            except Exception:
                pass

    def _get_service_and_fe(self):
        src = getattr(self, "source", None)
        service = getattr(src, "service", None) if src is not None else None
        if not isinstance(service, iPlayableServicePtr):
            return None, None, None
        info = None
        try:
            info = service.info()
        except Exception:
            info = None
        fe_info = None
        try:
            if hasattr(service, "frontendInfo"):
                fe_info = service.frontendInfo()
        except Exception:
            fe_info = None
        fe_data = None
        if fe_info is not None:
            for fn_name in ("getAll", "getFrontendData"):
                fn = getattr(fe_info, fn_name, None)
                if callable(fn):
                    try:
                        fe_data = fn(True) if fn_name == "getAll" else fn()
                        if fe_data:
                            break
                    except Exception:
                        try:
                            fe_data = fn()
                            if fe_data:
                                break
                        except Exception:
                            fe_data = None
        return service, info, fe_data

    def _snr_pct_val(self, fe_data):
        if not fe_data:
            return 0
        raw = fe_data.get("snr")
        if raw is None:
            raw = fe_data.get("SNR")
        if raw is None:
            return 0
        try:
            val = int(raw)
        except Exception:
            return 0
        pct = int(round((val * 100.0) / 65535.0)) if val > 100 else val
        return max(0, min(100, pct))

    def _snr_db_val(self, fe_data):
        if not fe_data:
            return None
        for k in ("snr_db", "SNR_DB", "snr"):
            if k in fe_data and fe_data[k] is not None:
                try:
                    v = float(fe_data[k])
                    if k == "snr" and v > 100.0:
                        return round(v / 1000.0 if v > 2000 else v / 100.0, 2)
                    if k == "snr" and v <= 30.0:
                        return round(v, 2)
                except Exception:
                    pass
        return None

    def _agc_pct_val(self, fe_data):
        if not fe_data:
            return 0
        raw = fe_data.get("agc")
        if raw is None:
            raw = fe_data.get("AGC")
        if raw is None:
            return 0
        try:
            val = int(raw)
        except Exception:
            return 0
        pct = int(round((val * 100.0) / 65535.0)) if val > 100 else val
        return max(0, min(100, pct))

    def _ber_val(self, fe_data):
        if not fe_data:
            return "0.00E-00"
        raw = fe_data.get("ber")
        if raw is None:
            raw = fe_data.get("BER")
        if raw is None:
            return "0.00E-00"
        try:
            b = int(raw)
            if b <= 0:
                return "0.00E-00"
            return "%.2E" % float(b)
        except Exception:
            s = str(raw).strip()
            return s if s else "0.00E-00"

    def _is_locked(self, fe_data):
        if not fe_data:
            return False
        for k in ("lock", "locked", "has_lock"):
            if k in fe_data:
                return bool(fe_data[k])
        return self._snr_pct_val(fe_data) > 0 or self._agc_pct_val(fe_data) > 0

    def _freq_str(self, fe_data):
        if not fe_data:
            return "N/A"
        freq = fe_data.get("frequency")
        if freq is None:
            return "N/A"
        try:
            f_val = float(freq)
            f_mhz = f_val / 1000.0 if f_val > 100000 else f_val
            freq_txt = "%.0f MHz" % f_mhz if abs(f_mhz - round(f_mhz)) < 0.05 else "%.2f MHz" % f_mhz
        except Exception:
            freq_txt = str(freq)

        pol_raw = fe_data.get("polarization")
        pol_map = {0: "H", 1: "V", 2: "L", 3: "R", "H": "H", "V": "V", "L": "L", "R": "R"}
        pol = pol_map.get(pol_raw, str(pol_raw) if pol_raw is not None else "")

        sr = fe_data.get("symbol_rate")
        sr_txt = ""
        if sr is not None:
            try:
                sr_val = int(sr)
                sr_txt = str(sr_val // 1000 if sr_val >= 100000 else sr_val)
            except Exception:
                sr_txt = str(sr)

        fec = fe_data.get("fec_inner")
        fec_map = {0: "Auto", 1: "1/2", 2: "2/3", 3: "3/4", 4: "5/6", 5: "7/8", 8: "3/5", 9: "4/5", 10: "8/9", 11: "9/10"}
        fec_txt = fec_map.get(fec, str(fec) if fec is not None else "")

        parts = [freq_txt]
        if pol:
            parts.append(pol)
        if sr_txt:
            parts.append(sr_txt)
        if fec_txt:
            parts.append(fec_txt)
        return " | ".join(parts)

    def _mod_str(self, fe_data):
        if not fe_data:
            return "DVB"
        sys_raw = fe_data.get("system")
        sys_map = {0: "DVB-S", 1: "DVB-S2", 2: "DVB-T", 3: "DVB-C", 4: "DVB-T2"}
        sys_txt = sys_map.get(sys_raw, str(sys_raw) if sys_raw is not None else "DVB")

        mod_raw = fe_data.get("modulation")
        mod_map = {0: "Auto", 1: "QPSK", 2: "8PSK", 3: "QAM16", 4: "QAM32", 5: "QAM64", 6: "QAM128", 7: "QAM256", 8: "16APSK", 9: "32APSK"}
        mod_txt = mod_map.get(mod_raw, str(mod_raw) if mod_raw is not None else "")
        return ("%s %s" % (sys_txt, mod_txt)).strip()

    def _call_info_name(self, info, service):
        if info is None:
            return ""
        try:
            res = info.getName()
            if res:
                return res
        except TypeError:
            pass
        except Exception:
            pass
        if service is not None:
            try:
                return info.getName(service) or ""
            except Exception:
                pass
        return ""

    def _call_info_string(self, info, service, tag):
        if info is None:
            return ""
        try:
            res = info.getInfoString(tag)
            if res:
                return res
        except TypeError:
            pass
        except Exception:
            pass
        if service is not None:
            try:
                return info.getInfoString(service, tag) or ""
            except Exception:
                pass
        return ""

    def _call_info_int(self, info, service, tag):
        if info is None:
            return 0
        try:
            return info.getInfo(tag)
        except TypeError:
            pass
        except Exception:
            pass
        if service is not None:
            try:
                return info.getInfo(service, tag)
            except Exception:
                pass
        return 0

    def _service_str(self, service, info):
        name = ""
        prov = ""
        orb = ""
        if info is not None:
            name = self._call_info_name(info, service)
            prov = self._call_info_string(info, service, iPlayableService.sProvider)
            try:
                orb_pos = self._call_info_int(info, service, iPlayableService.sOrbitalPosition)
                if orb_pos and orb_pos != 0xFFFFFFFF:
                    if orb_pos > 1800:
                        orb = "%.1fW" % ((3600 - orb_pos) / 10.0)
                    else:
                        orb = "%.1fE" % (orb_pos / 10.0)
            except Exception:
                pass
        if not name and hasattr(self.source, "getCurrentService"):
            try:
                ref = self.source.getCurrentService()
                if ref:
                    name = eServiceCenter.getInstance().info(ref).getName(ref) or ""
            except Exception:
                pass
        chunks = [c for c in (name.strip(), prov.strip(), orb.strip()) if c]
        return "  •  ".join(chunks) if chunks else "No Service"

    def _pid_str(self, service, info):
        if info is None:
            return "PIDs: N/A"

        def get_pid(tag):
            try:
                v = self._call_info_int(info, service, tag)
                return "%X" % v if v and v > 0 else "--"
            except Exception:
                return "--"

        sid = get_pid(iPlayableService.sSID)
        vpid = get_pid(iPlayableService.sVideoPID)
        apid = get_pid(iPlayableService.sAudioPID)
        pcr = get_pid(iPlayableService.sPCRPID)
        return "SID:%s  VPID:%s  APID:%s  PCR:%s" % (sid, vpid, apid, pcr)

    def _stream_str(self, service, info):
        if info is None:
            return "Stream: N/A"
        w = h = fps = 0
        try:
            w = self._call_info_int(info, service, iPlayableService.sVideoWidth) or 0
            h = self._call_info_int(info, service, iPlayableService.sVideoHeight) or 0
            fps = self._call_info_int(info, service, iPlayableService.sFrameRate) or 0
        except Exception:
            pass
        res = "%dx%d" % (w, h) if (w > 0 and h > 0) else "N/A"
        fps_s = "%.0ffps" % (fps / 1000.0) if fps > 100 else ("%dfps" % fps if fps > 0 else "")
        vcodec = ""
        try:
            vc = self._call_info_int(info, service, iPlayableService.sVideoType)
            vc_map = {0: "MPEG2", 1: "H.264", 2: "MPEG1", 3: "MPEG4", 4: "VC1", 5: "VC1-SM", 6: "HEVC"}
            vcodec = vc_map.get(vc, "")
        except Exception:
            pass
        parts = [p for p in (vcodec, res, fps_s) if p]
        return "  |  ".join(parts) if parts else "Stream: N/A"

    @cached
    def getText(self):
        service, info, fe_data = self._get_service_and_fe()
        if self.type == self.SNR_PCT:
            return "%d%%" % self._snr_pct_val(fe_data)
        if self.type == self.SNR_DB:
            db = self._snr_db_val(fe_data)
            pct = self._snr_pct_val(fe_data)
            return "%.2f dB (%d%%)" % (db, pct) if db is not None else "%d%%" % pct
        if self.type == self.AGC_PCT:
            return "%d%%" % self._agc_pct_val(fe_data)
        if self.type == self.BER_TEXT:
            return "BER: %s" % self._ber_val(fe_data)
        if self.type == self.LOCK_TEXT:
            return "LOCKED" if self._is_locked(fe_data) else "UNLOCKED"
        if self.type == self.FREQ_INFO:
            return self._freq_str(fe_data)
        if self.type == self.MOD_INFO:
            return self._mod_str(fe_data)
        if self.type == self.SERVICE_INFO:
            return self._service_str(service, info)
        if self.type == self.PID_INFO:
            return self._pid_str(service, info)
        if self.type == self.STREAM_INFO:
            return self._stream_str(service, info)
        return "%s  |  %s  |  %s" % (self._service_str(service, info), self._freq_str(fe_data), self._pid_str(service, info))

    text = property(getText)

    @cached
    def getValue(self):
        _, _, fe_data = self._get_service_and_fe()
        if self.type == self.AGC_PCT:
            return self._agc_pct_val(fe_data)
        return self._snr_pct_val(fe_data)

    value = property(getValue)

    range = 100

    def destroy(self):
        try:
            self._timer.stop()
        except Exception:
            pass
        Converter.destroy(self)
