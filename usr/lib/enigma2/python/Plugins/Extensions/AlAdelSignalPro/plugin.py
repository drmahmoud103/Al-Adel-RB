# -*- coding: utf-8 -*-
from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Sources.CurrentService import CurrentService
from enigma import eTimer

try:
    from Screens.InfoBar import InfoBar
except Exception:
    InfoBar = None

DOUBLE_CLICK_DELAY_MS = 700
_patched_infobars = {}


class AlAdelSignalProScreen(Screen):
    skin = None

    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = "AlAdelSignalPro"
        self["session.CurrentService"] = CurrentService(session.nav)
        self["actions"] = ActionMap(
            ["OkCancelActions", "InfobarActions"],
            {
                "cancel": self.close,
                "ok": self.close,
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
            for _, src in getattr(self, "source_list", {}).items():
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


class _InfoClickController(object):
    def __init__(self, infobar, orig_fn):
        self.infobar = infobar
        self.orig_fn = orig_fn
        self.pending_args = None
        self.pending_kwargs = None
        self.waiting_second = False
        self.timer = eTimer()
        try:
            self.timer.callback.append(self._fire_single_click)
        except Exception:
            pass

    def _fire_single_click(self):
        self.timer.stop()
        if not self.waiting_second:
            return
        self.waiting_second = False
        args = self.pending_args or ()
        kwargs = self.pending_kwargs or {}
        self.pending_args = None
        self.pending_kwargs = None
        if callable(self.orig_fn):
            try:
                self.orig_fn(*args, **kwargs)
            except Exception:
                pass
        elif self.infobar is not None and hasattr(self.infobar, "toggleShow"):
            try:
                self.infobar.toggleShow()
            except Exception:
                pass

    def _open_signal_screen(self):
        if self.infobar is None or not hasattr(self.infobar, "session"):
            return
        try:
            self.infobar.session.open(AlAdelSignalProScreen)
        except Exception:
            pass

    def on_info_press(self, *args, **kwargs):
        if self.waiting_second:
            self.waiting_second = False
            self.timer.stop()
            self.pending_args = None
            self.pending_kwargs = None
            self._open_signal_screen()
            return 1
        self.waiting_second = True
        self.pending_args = args
        self.pending_kwargs = kwargs
        self.timer.start(DOUBLE_CLICK_DELAY_MS, True)
        return 1


def _install_infobar_hook(infobar_instance):
    if infobar_instance is None:
        return
    key = id(infobar_instance)
    if key in _patched_infobars:
        return
    orig = getattr(infobar_instance, "showEventInfo", None)
    if not callable(orig):
        orig = getattr(infobar_instance, "showInfo", None)
    ctrl = _InfoClickController(infobar_instance, orig)
    _patched_infobars[key] = ctrl
    if callable(orig):
        setattr(infobar_instance, "showEventInfo", ctrl.on_info_press)
    try:
        infobar_instance["AAInfoActions"] = ActionMap(
            ["InfobarShowHideActions", "InfoBarActions"],
            {
                "showEventInfo": ctrl.on_info_press,
                "info": ctrl.on_info_press,
            },
            -1,
        )
    except Exception:
        pass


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
