import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

//! Page 1: job, layer, temperatures, AMS humidity, filament slots.
class P2SDetailView extends WatchUi.View {

    function initialize() {
        View.initialize();
    }

    function onShow() as Void {
        if (P2SData.stale(20)) {
            P2SCtl.get().refresh();
        }
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        P2SUi.begin(dc);
        var w = dc.getWidth();
        var h = dc.getHeight();
        var cx = w / 2;
        var c = P2SUi.center();

        var block = P2SUi.blocking();
        if (block != null) {
            P2SUi.errorPage(dc, block);
            return;
        }
        var d = P2SData.data();
        var st = P2SData.stateOf(d);
        var a = P2SData.attrs(d);
        P2SUi.ring(dc, null, P2SData.GREY);
        P2SUi.banner(dc);

        var font = Graphics.FONT_XTINY;
        var rowH = dc.getFontHeight(font) + 2;
        var y = (h - rowH * 8) / 2 + rowH / 2 + h * 2 / 100;
        var maxW = w * 66 / 100;

        // job
        var job = P2SData.text(a, "job");
        dc.setColor(P2SData.stateColor(st), Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, y, font,
            P2SUi.fitAt(dc, job.length() > 0 ? job : P2SData.stateName(st), font, y, maxW, false), c);
        y += rowH;

        // layer
        var l = P2SData.num(a, "layer");
        var ls = P2SData.num(a, "layers");
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, y, font, P2SData.str(Rez.Strings.Layer) + " " + val(l) + "/" + val(ls), c);
        y += rowH;

        // temperatures, humidity
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        P2SUi.items(dc, cx, y, font, [0, 1], [val(P2SData.num(a, "nozzle")) + "°", val(P2SData.num(a, "bed")) + "°"]);
        y += rowH;
        P2SUi.items(dc, cx, y, font, [2, 3], [val(P2SData.num(a, "chamber")) + "°", val(P2SData.num(a, "hum")) + " %"]);
        y += rowH;

        // slots
        var slots = a["slots"];
        for (var i = 0; i < 4; i++) {
            var col = "";
            var name = "";
            var act = false;
            if (slots instanceof Array && slots.size() > i && slots[i] instanceof Dictionary) {
                var s = slots[i] as Dictionary;
                col = P2SData.text(s, "c");
                name = P2SData.text(s, "t");
                act = s["a"] == true ? true : false;
            }
            var prefix = (i + 1).format("%d") + "  ";
            var label = prefix + P2SUi.fitAt(dc, name, font, y,
                P2SUi.chord(dc, y) - 30 - dc.getTextWidthInPixels(prefix, font), true);
            var tw = dc.getTextWidthInPixels(label, font);
            var total = tw + 30;
            var left = cx - total / 2;
            P2SUi.dot(dc, left + 8, y, 7, col, act);
            dc.setColor(act ? Graphics.COLOR_WHITE : Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(left + 30, y, font, label, Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
            y += rowH;
        }
    }

    private function val(n as Number or Null) as String {
        return n != null ? n.format("%d") : "--";
    }
}
