# -*- coding: utf-8 -*-
import time

from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Sources.CurrentService import CurrentService
from enigma import eTimer

try:
    from Screens.InfoBar import InfoBar
except Exception:
    InfoBar = None

DOUBLE_INFO_WINDOW = 5.0
_last_info_ts = 0.0
_patched_infobars = set()


class SL_LiveSignalScreen(Screen):
    skin = None

    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = "SL_LiveSignal"
        self["session.CurrentService"] = CurrentService(session.nav)
        self["actions"] = ActionMap(
            ["OkCancelActions"],
            {
                "cancel": self.close,
            },
            -2,
        )
        self._refresh_timer = eTimer()
        try:
            self._refresh_timer.callback.append(self._tick)
        except Exception:
            pass
        self._refresh_timer.start(600, False)

    def _tick(self):
        try:
            for _, src in self.source_list.items():
                if hasattr(src, "changed"):
                    src.changed((1,))
        except Exception:
            pass

    def close(self, *args):
        try:
            self._refresh_timer.stop()
        except Exception:
            pass
        Screen.close(self, *args)


def _open_live_signal(infobar_instance):
    if infobar_instance is None or not hasattr(infobar_instance, "session"):
        return
    try:
        infobar_instance.session.open(SL_LiveSignalScreen)
    except Exception:
        pass


def _wrap_infobar_info_action(infobar_instance, attr_name):
    orig = getattr(infobar_instance, attr_name, None)
    if not callable(orig) or getattr(orig, "_sl_info_pair_wrapped", False):
        return

    def wrapped(*args, **kwargs):
        global _last_info_ts
        now = time.time()
        # ضغطة أولى: تمرر مباشرة إلى الدالة الأصلية لفتح/إظهار InfoBar السفلي دون تأخير
        if _last_info_ts <= 0.0 or (now - _last_info_ts) > DOUBLE_INFO_WINDOW:
            _last_info_ts = now
            return orig(*args, **kwargs)
        # ضغطة ثانية خلال 5 ثوانٍ: تفتح Al-Adel Signal Pro
        _last_info_ts = 0.0
        _open_live_signal(infobar_instance)
        return None

    wrapped._sl_info_pair_wrapped = True
    setattr(infobar_instance, attr_name, wrapped)


def _install_infobar_hook(infobar_instance):
    if infobar_instance is None:
        return
    key = id(infobar_instance)
    if key in _patched_infobars:
        return
    _patched_infobars.add(key)
    for name in ("showEventInfo", "openEventView"):
        if hasattr(infobar_instance, name):
            _wrap_infobar_info_action(infobar_instance, name)


def _on_session_start(reason, **kwargs):
    session = kwargs.get("session")
    if session is None or InfoBar is None:
        return
    orig_open = session.open

    def hooked_open(*args, **kwargs):
        screen = orig_open(*args, **kwargs)
        if isinstance(screen, InfoBar):
            _install_infobar_hook(screen)
        return screen

    session.open = hooked_open


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            where=[PluginDescriptor.WHERE_SESSIONSTART],
            fnc=_on_session_start,
        )
    ]
