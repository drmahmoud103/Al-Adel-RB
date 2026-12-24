# -*- coding: utf-8 -*-
from Components.Converter.Converter import Converter
from Components.Element import cached


class AlAdelInfo(Converter):
    SNR_TEXT = 0
    AGC_TEXT = 1
    BER_TEXT = 2
    ORB_POS = 3
    PROVIDER_NAME = 4
    SERVICE_LINE = 5

    def __init__(self, type):
        Converter.__init__(self, type)
        mapping = {
            "SnrText": self.SNR_TEXT,
            "AgcText": self.AGC_TEXT,
            "BerText": self.BER_TEXT,
            "OrbPos": self.ORB_POS,
            "ProviderName": self.PROVIDER_NAME,
            "ServiceInfoLine": self.SERVICE_LINE,
        }
        if type not in mapping:
            raise ValueError("AlAdelInfo unsupported type: %s" % str(type))
        self.type = mapping[type]

    def _get_frontend_status(self):
        try:
            service = self.source.service
            if service is None:
                return None
            fe_info = service.frontendInfo()
            if fe_info is None:
                return None
            return fe_info.getFrontendStatus()
        except Exception:
            return None

    def _get_transponder_data(self):
        try:
            service = self.source.service
            if service is None:
                return {}
            fe_info = service.frontendInfo()
            if fe_info is None:
                return {}
            data = fe_info.getAll(False)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _get_service_info(self):
        try:
            return self.source.info
        except Exception:
            return None

    @cached
    def getText(self):
        try:
            if self.type == self.SNR_TEXT:
                status = self._get_frontend_status()
                if status and "tuner_signal_quality" in status:
                    val = int(status["tuner_signal_quality"] * 100 / 65536)
                    return "SNR: %d%%" % max(0, min(100, val))
                return "SNR: --"

            if self.type == self.AGC_TEXT:
                status = self._get_frontend_status()
                if status and "tuner_signal_power" in status:
                    val = int(status["tuner_signal_power"] * 100 / 65536)
                    return "AGC: %d%%" % max(0, min(100, val))
                return "AGC: --"

            if self.type == self.BER_TEXT:
                status = self._get_frontend_status()
                if status and "tuner_bit_error_rate" in status:
                    return "BER: %d" % int(status["tuner_bit_error_rate"])
                return "BER: 0"

            if self.type == self.ORB_POS:
                tp = self._get_transponder_data()
                pos = tp.get("orbital_position")
                if isinstance(pos, int):
                    if pos > 0:
                        return "%.1f°E" % (pos / 10.0)
                    if pos < 0:
                        return "%.1f°W" % (abs(pos) / 10.0)
                return ""

            if self.type == self.PROVIDER_NAME:
                info = self._get_service_info()
                service = self.source.service
                if info and service:
                    prov = info.getInfoString(service, info.sProvider)
                    return prov.strip() if prov else ""
                return ""

            if self.type == self.SERVICE_LINE:
                tp = self._get_transponder_data()
                parts = []
                freq = tp.get("frequency")
                sr = tp.get("symbol_rate")
                pol = tp.get("polarization")
                if isinstance(freq, int) and freq > 0:
                    parts.append("%d MHz" % int(round(freq / 1000.0)))
                if isinstance(pol, int):
                    pol_map = {0: "H", 1: "V", 2: "L", 3: "R"}
                    if pol in pol_map:
                        parts.append(pol_map[pol])
                if isinstance(sr, int) and sr > 0:
                    parts.append("%d" % int(round(sr / 1000.0)))
                return " | ".join(parts)

        except Exception:
            return ""
        return ""

    text = property(getText)
