import Toybox.Communications;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Timer;
import Toybox.WatchUi;

//! Page 2: camera snapshot, reloaded every 30 s while the page is shown.
class P2SCamView extends WatchUi.View {
    private var _img as WatchUi.BitmapResource or Graphics.BitmapReference or Null = null;
    private var _busy as Boolean = false;
    private var _failed as Boolean = false;
    private var _code as Number = 0;
    private var _due as Boolean = true;  // true = a download is wanted (page shown, or 30 s tick)
    private var _timer as Timer.Timer;

    function initialize() {
        View.initialize();
        _timer = new Timer.Timer();
    }

    function onShow() as Void {
        if (P2SData.stale(20)) {
            P2SCtl.get().refresh();
        }
        _due = true;
        _timer.start(method(:onTick), 30000, true);
    }

    function onHide() as Void {
        _timer.stop();
    }

    function onTick() as Void {
        _failed = false;
        _due = true;
        WatchUi.requestUpdate();  // onUpdate starts the download when it is due
    }

    private function camPath() as String {
        return P2SData.text(P2SData.attrs(P2SData.data()), "cam");
    }

    private function load(w as Number, h as Number) as Void {
        _busy = true;
        _due = false;
        Communications.makeImageRequest(P2SData.baseUrl() + camPath(), null, {
            :maxWidth => w * 84 / 100,
            :maxHeight => h * 84 / 100,
            :packingFormat => Communications.PACKING_FORMAT_JPG // stays compressed: a raw 381 px bitmap does not fit the app heap
        }, method(:onImage));
    }

    function onImage(code as Number, data as WatchUi.BitmapResource or Graphics.BitmapReference or Null) as Void {
        _busy = false;
        if (code == 200 && data != null) {
            _img = data;
            _failed = false;
        } else {
            _failed = true;
            _code = code;
        }
        WatchUi.requestUpdate();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        P2SUi.begin(dc);
        var w = dc.getWidth();
        var h = dc.getHeight();
        var c = P2SUi.center();

        var block = P2SUi.blocking();
        if (block != null) {
            P2SUi.errorPage(dc, block);
            return;
        }
        P2SUi.ring(dc, null, P2SData.GREY);

        if (_due && !_busy && P2SData.settingsOk() && camPath().length() > 0 && P2SData.data() != null) {
            load(w, h);
        }

        var img = _img;
        if (img instanceof Graphics.BitmapReference) {
            img = img.get() as WatchUi.BitmapResource;
        }
        if (img != null && !(_failed && camPath().length() == 0)) {
            dc.drawBitmap((w - img.getWidth()) / 2, (h - img.getHeight()) / 2, img);
            P2SUi.banner(dc);
            return;
        }
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(w / 2, h / 2, Graphics.FONT_SMALL,
            _busy ? P2SData.str(Rez.Strings.CamLoading)
                  : P2SData.str(Rez.Strings.NoCamera) + (_code != 0 ? "\n(" + _code + ")" : ""), c);
        P2SUi.banner(dc);
    }
}
