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
_active_session = None
_scan_timer = None


class AlAdelSignalProScreen(Screen):
    skin = None

    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = "AlAdelSignalPro"
        self["session.CurrentService"] = CurrentService(session.nav)
        self["actions"] = ActionMap(
            ["OkCancelActions", "InfobarActions", "ColorActions"],
            {
                "cancel": self.close,
            },
            -1,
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
    def __init__(self, infobar):
        self.infobar = infobar
        self.waiting_second = False
        self.timer = eTimer()
        try:
            self.timer.callback.append(self._fire_single_click)
        except Exception:
            pass

    def _call_original_infobar(self):
        ib = self.infobar
        if ib is None:
            return
        for method_name in ("toggleShow", "showInfo", "showEventInfo"):
            fn = getattr(ib, "_orig_" + method_name, None)
            if callable(fn):
                try:
                    fn()
                    return
                except Exception:
                    pass
        for method_name in ("toggleShow", "showInfo", "showEventInfo"):
            fn = getattr(ib, method_name, None)
            if callable(fn) and fn != self.on_info_press:
                try:
                    fn()
                    return
                except Exception:
                    pass

    def _open_signal_screen(self):
        ib = self.infobar
        sess = getattr(ib, "session", None) or _active_session
        if sess is None:
            return
        try:
            sess.open(AlAdelSignalProScreen)
        except Exception:
            pass

    def _fire_single_click(self):
        self.timer.stop()
        if not self.waiting_second:
            return
        self.waiting_second = False
        self._call_original_infobar()

    def on_info_press(self, *args, **kwargs):
        if self.waiting_second:
            self.waiting_second = False
            self.timer.stop()
            self._open_signal_screen()
            return 1
        self.waiting_second = True
        self.timer.start(DOUBLE_CLICK_DELAY_MS, True)
        return 1


def _install_infobar_hook(infobar_instance):
    if infobar_instance is None:
        return
    key = id(infobar_instance)
    if key in _patched_infobars:
        return
    ctrl = _InfoClickController(infobar_instance)
    _patched_infobars[key] = ctrl

    for method_name in ("showEventInfo", "showInfo"):
        orig = getattr(infobar_instance, method_name, None)
        if callable(orig) and orig != ctrl.on_info_press:
            setattr(infobar_instance, "_orig_" + method_name, orig)
            try:
                setattr(infobar_instance, method_name, ctrl.on_info_press)
            except Exception:
                pass

    try:
        infobar_instance["AlAdelInfoActions"] = ActionMap(
            ["InfobarShowHideActions", "InfoBarActions", "InfobarActions", "InfoBarEPGActions", "EPGSelectActions"],
            {
                "showEventInfo": ctrl.on_info_press,
                "info": ctrl.on_info_press,
                "InfoPressed": ctrl.on_info_press,
                "toggleInfo": ctrl.on_info_press,
                "showInfo": ctrl.on_info_press,
            },
            -1,
        )
    except Exception:
        pass


def _scan_session_screens():
    global _scan_timer
    sess = _active_session
    if sess is None or InfoBar is None:
        return
    try:
        dlg_stack = getattr(sess, "dialog_stack", [])
        for entry in dlg_stack:
            scr = entry[0] if isinstance(entry, (tuple, list)) and entry else entry
            if isinstance(scr, InfoBar):
                _install_infobar_hook(scr)
        cur = getattr(sess, "current_dialog", None)
        if isinstance(cur, InfoBar):
            _install_infobar_hook(cur)
        if getattr(InfoBar, "instance", None) is not None:
            _install_infobar_hook(InfoBar.instance)
    except Exception:
        pass
    if len(_patched_infobars) > 0 and _scan_timer is not None:
        try:
            _scan_timer.stop()
        except Exception:
            pass


def _on_session_start(reason, **kwargs):
    global _active_session, _scan_timer
    session = kwargs.get("session")
    if session is None or InfoBar is None:
        return
    _active_session = session

    if not getattr(session, "_aladel_open_hooked", False):
        orig_open = session.open

        def hooked_open(*args, **kwargs):
            screen = orig_open(*args, **kwargs)
            if isinstance(screen, InfoBar):
                _install_infobar_hook(screen)
            _scan_session_screens()
            return screen

        session.open = hooked_open
        session._aladel_open_hooked = True

    _scan_session_screens()
    _scan_timer = eTimer()
    try:
        _scan_timer.callback.append(_scan_session_screens)
    except Exception:
        pass
    _scan_timer.start(1000, False)


def _open_from_plugin_menu(session, **kwargs):
    if session is not None:
        session.open(AlAdelSignalProScreen)


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            where=[PluginDescriptor.WHERE_SESSIONSTART],
            fnc=_on_session_start,
        ),
        PluginDescriptor(
            name="Al-Adel Signal Pro",
            description="Satellite Signal & Stream Monitor",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU],
            fnc=_open_from_plugin_menu,
        ),
    ]
