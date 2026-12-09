import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

(:glance)
class P2SApp extends Application.AppBase {

    function initialize() {
        AppBase.initialize();
    }

    (:typecheck(disableGlanceCheck))
    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        P2SCtl.get().start();
        return [new P2SMainView(), new P2SDelegate(0)];
    }

    function getGlanceView() as [WatchUi.GlanceView] or [WatchUi.GlanceView, WatchUi.GlanceViewDelegate] or Null {
        return [new P2SGlance()];
    }

    //! Settings edited in Garmin Connect: download with the new address / token straight away.
    (:typecheck(disableGlanceCheck))
    function onSettingsChanged() as Void {
        P2SData.clearCache();
        P2SCtl.get().refresh();
        WatchUi.requestUpdate();
    }
}
