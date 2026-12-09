import Toybox.Lang;
import Toybox.WatchUi;

//! Input for all pages: swipe / DOWN-UP buttons switch pages, START / tap opens the control menu.
class P2SDelegate extends WatchUi.BehaviorDelegate {
    private var _page as Number;

    function initialize(page as Number) {
        BehaviorDelegate.initialize();
        _page = page;
    }

    private function go(page as Number, tr as WatchUi.SlideType) as Void {
        var v;
        if (page == 0) {
            v = new P2SMainView();
        } else if (page == 1) {
            v = new P2SDetailView();
        } else {
            v = new P2SCamView();
        }
        WatchUi.switchToView(v, new P2SDelegate(page), tr);
    }

    function onNextPage() as Boolean {
        if (_page < 2) {
            go(_page + 1, WatchUi.SLIDE_UP);
        }
        return true;
    }

    function onPreviousPage() as Boolean {
        if (_page > 0) {
            go(_page - 1, WatchUi.SLIDE_DOWN);
        }
        return true;
    }

    function onSelect() as Boolean {
        P2SMenu.open();
        return true;
    }

    function onMenu() as Boolean {
        P2SMenu.open();
        return true;
    }

    //! BACK on a sub-page returns to the main page, on the main page it exits.
    function onBack() as Boolean {
        if (_page > 0) {
            go(0, WatchUi.SLIDE_DOWN);
            return true;
        }
        return false;
    }
}
