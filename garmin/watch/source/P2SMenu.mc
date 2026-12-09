import Toybox.Lang;
import Toybox.WatchUi;

//! Menu2 "Ovládání": only actions valid for the current printer state.
module P2SMenu {

    function open() as Void {
        var d = P2SData.data();
        var st = P2SData.stateOf(d);
        var a = P2SData.attrs(d);
        var ents = P2SData.dict(a, "ents");
        var menu = new WatchUi.Menu2({:title => P2SData.str(Rez.Strings.MenuTitle)});
        var run = st.equals("running");
        var pau = st.equals("pause");
        if (run && P2SData.text(ents, "pause").length() > 0) {
            menu.addItem(new WatchUi.MenuItem(P2SData.str(Rez.Strings.MiPause), null, :pause, {}));
        }
        if (pau && P2SData.text(ents, "resume").length() > 0) {
            menu.addItem(new WatchUi.MenuItem(P2SData.str(Rez.Strings.MiResume), null, :resume, {}));
        }
        if ((run || pau) && P2SData.text(ents, "stop").length() > 0) {
            menu.addItem(new WatchUi.MenuItem(P2SData.str(Rez.Strings.MiStop), null, :stop, {}));
        }
        if (P2SData.text(ents, "light").length() > 0) {
            var on = a["light"];
            var sub = on == true ? P2SData.str(Rez.Strings.LightOn)
                : (on == false ? P2SData.str(Rez.Strings.LightOff) : null);
            menu.addItem(new WatchUi.MenuItem(P2SData.str(Rez.Strings.MiLight), sub, :light, {}));
        }
        menu.addItem(new WatchUi.MenuItem(P2SData.str(Rez.Strings.MiRefresh), null, :refresh, {}));
        WatchUi.pushView(menu, new P2SMenuDelegate(), WatchUi.SLIDE_IMMEDIATE);
    }
}

class P2SMenuDelegate extends WatchUi.Menu2InputDelegate {
    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId();
        WatchUi.popView(WatchUi.SLIDE_IMMEDIATE);  // close the menu first
        if (id == :refresh) {
            P2SCtl.get().refresh();
        } else if (id == :pause) {
            ask(P2SData.str(Rez.Strings.CfPause), :pause);
        } else if (id == :stop) {
            ask(P2SData.str(Rez.Strings.CfStop), :stop);
        } else if (id == :resume) {
            P2SCtl.get().act(:resume);
        } else if (id == :light) {
            P2SCtl.get().act(:light);
        }
    }

    private function ask(msg as String, kind as Symbol) as Void {
        WatchUi.pushView(new WatchUi.Confirmation(msg), new P2SConfirm(kind), WatchUi.SLIDE_IMMEDIATE);
    }
}

class P2SConfirm extends WatchUi.ConfirmationDelegate {
    private var _kind as Symbol;

    function initialize(kind as Symbol) {
        ConfirmationDelegate.initialize();
        _kind = kind;
    }

    function onResponse(response as WatchUi.Confirm) as Boolean {
        if (response == WatchUi.CONFIRM_YES) {
            P2SCtl.get().act(_kind);
        }
        return true;
    }
}
