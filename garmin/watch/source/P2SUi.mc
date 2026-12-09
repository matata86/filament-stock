import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

//! Drawing helpers shared by the pages (not in the glance).
module P2SUi {

    function center() as Number {
        return Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER;
    }

    function begin(dc as Graphics.Dc) as Void {
        if (dc has :setAntiAlias) {
            dc.setAntiAlias(true);
        }
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();
    }

    //! Progress ring at the screen edge from 12 o'clock, clockwise. p == null: track only.
    function ring(dc as Graphics.Dc, p as Number or Null, color as Number) as Void {
        var w = dc.getWidth();
        var cx = w / 2;
        var cy = dc.getHeight() / 2;
        var r = w / 2 - 8;
        dc.setPenWidth(12);
        dc.setColor(0x3A3A3A, Graphics.COLOR_TRANSPARENT);
        dc.drawCircle(cx, cy, r);
        if (p != null && p > 0) {
            dc.setColor(color, Graphics.COLOR_TRANSPARENT);
            if (p >= 100) {
                dc.drawCircle(cx, cy, r);
            } else {
                dc.drawArc(cx, cy, r, Graphics.ARC_CLOCKWISE, 90, (90 - p * 360 / 100 + 360) % 360);
            }
        }
        dc.setPenWidth(1);
    }

    //! Shortens the text until it fits into maxW pixels.
    function fit(dc as Graphics.Dc, s as String, font as Graphics.FontType, maxW as Number) as String {
        while (s.length() > 1 && dc.getTextWidthInPixels(s, font) > maxW) {
            s = s.substring(0, s.length() - 1) as String;
        }
        return s;
    }

    //! Word wrap into lines no wider than maxW.
    function wrap(dc as Graphics.Dc, s as String, font as Graphics.FontType, maxW as Number) as Array<String> {
        var lines = [] as Array<String>;
        var cur = "";
        var rest = s;
        while (rest.length() > 0) {
            var i = rest.find(" ");
            var word = rest;
            if (i == null) {
                rest = "";
            } else {
                word = rest.substring(0, i) as String;
                rest = rest.substring(i + 1, rest.length()) as String;
            }
            var t = cur.length() == 0 ? word : cur + " " + word;
            if (cur.length() > 0 && dc.getTextWidthInPixels(t, font) > maxW) {
                lines.add(cur);
                cur = word;
            } else {
                cur = t;
            }
        }
        if (cur.length() > 0) {
            lines.add(cur);
        }
        return lines;
    }

    //! Several differently sized pieces of text on one line, the whole line centred on cx.
    function parts(dc as Graphics.Dc, cx as Number, cy as Number, texts as Array<String>,
            fonts as Array<Graphics.FontType>, color as Number) as Void {
        var total = 0;
        for (var i = 0; i < texts.size(); i++) {
            total += dc.getTextWidthInPixels(texts[i], fonts[i]);
        }
        var big = dc.getFontHeight(fonts[0]);
        var x = cx - total / 2;
        dc.setColor(color, Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < texts.size(); i++) {
            var dy = (big - dc.getFontHeight(fonts[i])) / 4;  // small units sit slightly lower
            dc.drawText(x, cy + dy, fonts[i], texts[i], Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
            x += dc.getTextWidthInPixels(texts[i], fonts[i]);
        }
    }

    //! "RRGGBB" -> color number, null for empty / bad value.
    function rgb(c as String) as Number or Null {
        if (c.length() != 6) {
            return null;
        }
        return c.toNumberWithBase(16);
    }

    //! Filament dot: filled in its colour (or an empty outline), a ring around the active one.
    function dot(dc as Graphics.Dc, x as Number, y as Number, r as Number, c as String, active as Boolean) as Void {
        var color = rgb(c);
        if (color != null) {
            dc.setColor(color, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(x, y, r);
            if (color < 0x303030) {  // black filament would vanish on the black background
                dc.setColor(0x707070, Graphics.COLOR_TRANSPARENT);
                dc.setPenWidth(2);
                dc.drawCircle(x, y, r);
            }
        } else {
            dc.setColor(0x606060, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(2);
            dc.drawCircle(x, y, r);
        }
        if (active) {
            dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(3);
            dc.drawCircle(x, y, r + 7);
        }
        dc.setPenWidth(1);
    }

    //! Error code that replaces the whole page (missing settings, 401, 404, or no data at all), else null.
    function blocking() as Number or Null {
        var err = P2SData.error();
        if (err == null) {
            return null;
        }
        if (err == P2SData.E_SETTINGS || err == 401 || err == 404 || P2SData.data() == null) {
            return err;
        }
        return null;
    }

    function errTitle(code as Number) as String {
        if (code == P2SData.E_SETTINGS) {
            return P2SData.str(Rez.Strings.ErrSettingsT);
        } else if (P2SData.isPhoneError(code)) {
            return P2SData.str(Rez.Strings.ErrPhoneT);
        } else if (code == 401) {
            return P2SData.str(Rez.Strings.Err401T);
        } else if (code == 404) {
            return P2SData.str(Rez.Strings.Err404T);
        }
        return P2SData.str(Rez.Strings.ErrOtherT);
    }

    function errHint(code as Number) as String {
        if (code == P2SData.E_SETTINGS) {
            return P2SData.str(Rez.Strings.ErrSettingsH);
        } else if (P2SData.isPhoneError(code)) {
            return P2SData.str(Rez.Strings.ErrPhoneH);
        } else if (code == 401) {
            return P2SData.str(Rez.Strings.Err401H);
        } else if (code == 404) {
            return P2SData.str(Rez.Strings.Err404H);
        }
        return P2SData.str(Rez.Strings.ErrOtherH) + " " + code;
    }

    //! Full-page error: title plus a hint for the user.
    function errorPage(dc as Graphics.Dc, code as Number) as Void {
        var w = dc.getWidth();
        var h = dc.getHeight();
        var cx = w / 2;
        ring(dc, null, P2SData.RED);
        dc.setColor(P2SData.ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, h * 25 / 100, Graphics.FONT_SMALL,
            fit(dc, errTitle(code), Graphics.FONT_SMALL, w * 70 / 100), center());
        var lines = wrap(dc, errHint(code), Graphics.FONT_XTINY, w * 66 / 100);
        var lh = dc.getFontHeight(Graphics.FONT_XTINY);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < lines.size() && i < 7; i++) {
            dc.drawText(cx, h * 40 / 100 + i * lh, Graphics.FONT_XTINY, lines[i], center());
        }
    }

    //! Message (action result or cached error) in the title slot. Returns true when drawn.
    function banner(dc as Graphics.Dc) as Boolean {
        var y = dc.getHeight() * 12 / 100;
        var maxW = dc.getWidth() * 60 / 100;
        var n = P2SCtl.get().noticeText;
        if (n != null) {
            dc.setColor(P2SCtl.get().noticeOk ? P2SData.GREEN : P2SData.RED, Graphics.COLOR_TRANSPARENT);
            dc.drawText(dc.getWidth() / 2, y, Graphics.FONT_XTINY, fit(dc, n, Graphics.FONT_XTINY, maxW), center());
            return true;
        }
        var err = P2SData.error();
        if (err != null) {
            dc.setColor(P2SData.RED, Graphics.COLOR_TRANSPARENT);
            dc.drawText(dc.getWidth() / 2, y, Graphics.FONT_XTINY,
                fit(dc, P2SData.errShort(err), Graphics.FONT_XTINY, maxW), center());
            return true;
        }
        return false;
    }

    //! Usable text width at height y: chord of the circle inside the ring, minus a margin.
    function chord(dc as Graphics.Dc, y as Number) as Number {
        var r = dc.getWidth() / 2 - 22;
        var dy = y - dc.getHeight() / 2;
        var v = r * r - dy * dy;
        if (v <= 0) {
            return 0;
        }
        var x = r.toFloat();  // Newton iterations for sqrt(v), no Math import needed
        for (var i = 0; i < 12; i++) {
            x = (x + v / x) / 2;
        }
        return (2 * x).toNumber() - 8;
    }

    //! Fits s into the circle width at y; if it does not, a brand prefix (first word) goes first, then characters.
    function fitAt(dc as Graphics.Dc, s as String, font as Graphics.FontType, y as Number, maxW as Number,
            dropPrefix as Boolean) as String {
        var w = chord(dc, y);
        if (w > maxW) {
            w = maxW;
        }
        if (dropPrefix && dc.getTextWidthInPixels(s, font) > w) {
            var i = s.find(" ");
            if (i != null && i > 0 && i < s.length() - 3) {
                s = s.substring(i + 1, s.length()) as String;
            }
        }
        return fit(dc, s, font, w);
    }

    // ---- vector icons, box s x s with top-left (x, y) ----

    function iconNozzle(dc as Graphics.Dc, x as Number, y as Number, s as Number) as Void {
        dc.fillRectangle(x + s / 6, y, s * 2 / 3 + 1, s / 4);
        dc.fillPolygon([[x + s / 6, y + s / 4 + 1], [x + s * 5 / 6, y + s / 4 + 1], [x + s / 2, y + s]]);
    }

    function iconBed(dc as Graphics.Dc, x as Number, y as Number, s as Number) as Void {
        dc.fillRectangle(x, y + s * 3 / 4, s, s / 4 + 1);
        for (var i = 0; i < 3; i++) {  // heat waves
            var hx = x + s / 6 + i * s * 5 / 12;
            dc.drawLine(hx, y + s * 2 / 3, hx + s / 8, y + s / 3);
            dc.drawLine(hx + s / 8, y + s / 3, hx, y);
        }
    }

    function iconChamber(dc as Graphics.Dc, x as Number, y as Number, s as Number) as Void {
        dc.setPenWidth(2);
        dc.drawRectangle(x + 1, y + 1, s - 2, s - 2);
        dc.setPenWidth(1);
    }

    function iconDrop(dc as Graphics.Dc, x as Number, y as Number, s as Number) as Void {
        var r = s * 3 / 8;
        dc.fillCircle(x + s / 2, y + s - r, r);
        dc.fillPolygon([[x + s / 2, y], [x + s / 2 - r + 1, y + s - r - r / 2], [x + s / 2 + r - 1, y + s - r - r / 2]]);
    }

    //! One centred line of [icon, value text] items. Shrinks icon and gaps when the line does not fit.
    //! kinds: 0 nozzle, 1 bed, 2 chamber, 3 drop.
    function items(dc as Graphics.Dc, cx as Number, y as Number, font as Graphics.FontType,
            kinds as Array<Number>, texts as Array<String>) as Void {
        var fh = dc.getFontHeight(font);
        var avail = chord(dc, y);
        var s = fh * 7 / 10;
        var gap = s / 3;
        var sep = s * 2 / 3 + 4;
        var tw = 0;
        for (var i = 0; i < texts.size(); i++) {
            tw += dc.getTextWidthInPixels(texts[i], font);
        }
        var n = texts.size();
        var total = n * (s + gap) + tw + (n - 1) * sep;
        if (total > avail) {  // tighten
            gap = 2;
            sep = 6;
            total = n * (s + gap) + tw + (n - 1) * sep;
        }
        var x = cx - total / 2;
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < n; i++) {
            var top = y - s / 2;
            if (kinds[i] == 0) {
                iconNozzle(dc, x, top, s);
            } else if (kinds[i] == 1) {
                iconBed(dc, x, top, s);
            } else if (kinds[i] == 2) {
                iconChamber(dc, x, top, s);
            } else {
                iconDrop(dc, x, top, s);
            }
            x += s + gap;
            dc.drawText(x, y, font, texts[i], Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
            x += dc.getTextWidthInPixels(texts[i], font) + sep;
        }
    }
}
