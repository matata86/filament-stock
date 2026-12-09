import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

//! Page 0: progress ring, remaining time, percent, finish time, filament dots.
class P2SMainView extends WatchUi.View {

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
        if (d == null) {
            P2SUi.ring(dc, null, P2SData.GREY);
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            dc.drawText(cx, h / 2, Graphics.FONT_SMALL, P2SData.str(Rez.Strings.Loading), c);
            return;
        }

        var st = P2SData.stateOf(d);
        var a = P2SData.attrs(d);
        var color = P2SData.stateColor(st);
        var pct = P2SData.num(a, "pct");
        var active = st.equals("running") || st.equals("pause");
        var ringPct = pct;
        if (st.equals("finish")) {
            ringPct = 100;
        } else if (!active && !st.equals("prepare")) {
            ringPct = null;
        }
        P2SUi.ring(dc, ringPct, color);

        // title slot: "P2S" or a message
        if (!P2SUi.banner(dc)) {
            dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(cx, h * 12 / 100, Graphics.FONT_XTINY, "PrintHub", c);
        }

        if (active) {
            drawRemaining(dc, cx, h * 31 / 100, P2SData.num(a, "rem_min"));
            dc.setColor(color, Graphics.COLOR_TRANSPARENT);
            dc.drawText(cx, h * 50 / 100, Graphics.FONT_MEDIUM,
                (pct != null ? pct.format("%d") : "--") + " %", c);
            var endStr = P2SData.text(a, "end");
            if (st.equals("pause")) {
                dc.setColor(P2SData.ORANGE, Graphics.COLOR_TRANSPARENT);
                dc.drawText(cx, h * 64 / 100, Graphics.FONT_SMALL, P2SData.str(Rez.Strings.StPause), c);
            } else if (endStr.length() > 0) {
                dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
                dc.drawText(cx, h * 64 / 100, Graphics.FONT_SMALL, P2SData.str(Rez.Strings.EndAt) + " " + endStr, c);
            }
        } else {
            dc.setColor(color, Graphics.COLOR_TRANSPARENT);
            dc.drawText(cx, h * 36 / 100, Graphics.FONT_MEDIUM,
                P2SUi.fit(dc, P2SData.stateName(st), Graphics.FONT_MEDIUM, w * 70 / 100), c);
            if (st.equals("prepare") && pct != null) {
                dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
                dc.drawText(cx, h * 50 / 100, Graphics.FONT_SMALL, pct.format("%d") + " %", c);
            }
            var job = P2SData.text(a, "job");
            if (job.length() > 0 && !st.equals("offline") && !st.equals("idle")) {
                dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
                dc.drawText(cx, h * 63 / 100, Graphics.FONT_XTINY,
                    P2SUi.fit(dc, job, Graphics.FONT_XTINY, w * 62 / 100), c);
            }
        }

        drawSlots(dc, cx, h * 82 / 100, a);
    }

    //! "1h 18m" / "45m" / "--"
    private function drawRemaining(dc as Graphics.Dc, cx as Number, y as Number, min as Number or Null) as Void {
        var big = Graphics.FONT_NUMBER_MEDIUM;
        var small = Graphics.FONT_MEDIUM;
        var texts;
        var fonts;
        if (min == null || min < 0) {
            texts = ["--"];
            fonts = [big];
        } else if (min >= 60) {
            texts = [(min / 60).format("%d"), "h ", (min % 60).format("%d"), "m"];
            fonts = [big, small, big, small];
        } else {
            texts = [min.format("%d"), "m"];
            fonts = [big, small];
        }
        P2SUi.parts(dc, cx, y, texts as Array<String>, fonts as Array<Graphics.FontType>, Graphics.COLOR_WHITE);
    }

    //! Four filament dots; the active slot has a ring around it.
    private function drawSlots(dc as Graphics.Dc, cx as Number, y as Number, a as Dictionary) as Void {
        var slots = a["slots"];
        var step = dc.getWidth() * 12 / 100;
        for (var i = 0; i < 4; i++) {
            var x = cx + (i * 2 - 3) * step / 2;
            var col = "";
            var act = false;
            if (slots instanceof Array && slots.size() > i && slots[i] instanceof Dictionary) {
                var s = slots[i] as Dictionary;
                col = P2SData.text(s, "c");
                act = s["a"] == true ? true : false;
            }
            P2SUi.dot(dc, x, y, dc.getWidth() * 3 / 100, col, act);
        }
    }
}
