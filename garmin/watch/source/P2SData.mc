import Toybox.Application;
import Toybox.Application.Properties;
import Toybox.Application.Storage;
import Toybox.Communications;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Time;
import Toybox.WatchUi;

//! Shared by the glance and the app: settings, cache in Storage, state helpers.
//! The PrintHub integration (a sensor ending in _watch) computes everything, the watch only displays it.
(:glance)
module P2SData {

    const E_SETTINGS = 9001;
    const GREEN = 0x00AE42;
    const ORANGE = 0xFF9800;
    const RED = 0xE53935;
    const GREY = 0x9E9E9E;

    // ---- settings ----

    function trim(s as String) as String {
        var ch = s.toCharArray();
        var a = 0;
        var b = ch.size();
        while (a < b && ch[a].toNumber() <= 32) {
            a++;
        }
        while (b > a && ch[b - 1].toNumber() <= 32) {
            b--;
        }
        return s.substring(a, b) as String;
    }

    //! Address from settings: trimmed, scheme added, no trailing "/" and no trailing "/api".
    function baseUrl() as String {
        var v = Properties.getValue("url");
        if (!(v instanceof String)) {
            return "";
        }
        var s = trim(v);
        var changed = true;
        while (changed) {
            changed = false;
            var n = s.length();
            if (n > 0 && (s.substring(n - 1, n) as String).equals("/")) {
                s = s.substring(0, n - 1) as String;
                changed = true;
            } else if (n >= 4 && (s.substring(n - 4, n) as String).toLower().equals("/api")) {
                s = s.substring(0, n - 4) as String;
                changed = true;
            }
        }
        var low = s.toLower();
        if (s.length() == 0) {
            return "";
        }
        if (low.find("http://") != 0 && low.find("https://") != 0) {
            s = "https://" + s;
        }
        return s.length() > 8 ? s : "";
    }

    //! Token from settings, without whitespace and without a pasted "Bearer " prefix.
    function token() as String {
        var v = Properties.getValue("token");
        if (!(v instanceof String)) {
            return "";
        }
        var s = trim(v);
        if (s.toLower().find("bearer ") == 0) {
            s = trim(s.substring(7, s.length()) as String);
        }
        return s;
    }

    //! Entity from settings, or "" = auto.
    function entitySetting() as String {
        var v = Properties.getValue("entity");
        if (!(v instanceof String)) {
            return "";
        }
        var s = trim(v);
        if (s.length() > 0 && s.find(".") == null) {
            s = "sensor." + s;
        }
        return s;
    }

    //! Entity to read: the setting, else the one found by auto-detect (empty until found).
    function entity() as String {
        var e = entitySetting();
        if (e.length() > 0) {
            return e;
        }
        var f = Storage.getValue("ent");
        return f instanceof String ? f : "";
    }

    function settingsOk() as Boolean {
        return baseUrl().length() > 0 && token().length() > 0;
    }

    // ---- cache ----

    function data() as Dictionary or Null {
        var d = Storage.getValue("d");
        return d instanceof Dictionary ? d : null;
    }

    function error() as Number or Null {
        var e = Storage.getValue("err");
        return e instanceof Number ? e : null;
    }

    function stale(maxAge as Number) as Boolean {
        var at = Storage.getValue("at");
        return !(at instanceof Number) || Time.now().value() - at > maxAge;
    }

    //! Copy without null values (Storage dislikes them) and without unknown value types.
    function clean(v as Object or Null) as Object or Null {
        if (v instanceof Dictionary) {
            var out = {};
            var keys = v.keys();
            for (var i = 0; i < keys.size(); i++) {
                var x = clean(v[keys[i]] as Object or Null);
                if (x != null) {
                    out[keys[i]] = x;
                }
            }
            return out;
        }
        if (v instanceof Array) {
            var arr = [];
            for (var i = 0; i < v.size(); i++) {
                var x = clean(v[i] as Object or Null);
                arr.add(x != null ? x : "");
            }
            return arr;
        }
        return v;
    }

    function save(d as Dictionary) as Void {
        var c = clean(d);
        if (c instanceof Dictionary) {
            Storage.setValue("d", c as Dictionary<Storage.KeyType, Storage.ValueType>);
            Storage.setValue("at", Time.now().value());
            Storage.deleteValue("err");
        }
    }

    //! Settings changed: the old data belongs to another address / token.
    function clearCache() as Void {
        Storage.deleteValue("ent");
        Storage.deleteValue("d");
        Storage.deleteValue("at");
        Storage.deleteValue("err");
    }

    function saveErr(code as Number) as Void {
        Storage.setValue("err", code);
    }

    // ---- reading the sensor ----

    function attrs(d as Dictionary or Null) as Dictionary {
        if (d == null) {
            return {};
        }
        var a = d["attributes"];
        return a instanceof Dictionary ? a : {};
    }

    //! running, pause, prepare, finish, failed, idle, offline (anything else = offline)
    function stateOf(d as Dictionary or Null) as String {
        if (d == null) {
            return "offline";
        }
        var s = d["state"];
        if (!(s instanceof String)) {
            return "offline";
        }
        if (s.equals("running") || s.equals("pause") || s.equals("prepare") || s.equals("finish")
            || s.equals("failed") || s.equals("idle")) {
            return s;
        }
        return "offline";
    }

    function num(d as Dictionary or Null, key as String) as Number or Null {
        if (d == null) {
            return null;
        }
        var v = d[key];
        if (v instanceof Number) {
            return v;
        }
        if (v instanceof Long || v instanceof Float || v instanceof Double) {
            return v.toNumber();
        }
        return null;
    }

    function text(d as Dictionary or Null, key as String) as String {
        if (d == null) {
            return "";
        }
        var v = d[key];
        return v instanceof String ? v : "";
    }

    function dict(d as Dictionary or Null, key as String) as Dictionary {
        if (d == null) {
            return {};
        }
        var v = d[key];
        return v instanceof Dictionary ? v : {};
    }

    function str(id as ResourceId) as String {
        return WatchUi.loadResource(id) as String;
    }

    function stateName(st as String) as String {
        if (st.equals("running")) {
            return str(Rez.Strings.StRunning);
        } else if (st.equals("pause")) {
            return str(Rez.Strings.StPause);
        } else if (st.equals("prepare")) {
            return str(Rez.Strings.StPrepare);
        } else if (st.equals("finish")) {
            return str(Rez.Strings.StFinish);
        } else if (st.equals("failed")) {
            return str(Rez.Strings.StFailed);
        } else if (st.equals("idle")) {
            return str(Rez.Strings.StIdle);
        }
        return str(Rez.Strings.StOffline);
    }

    function stateColor(st as String) as Number {
        if (st.equals("pause")) {
            return ORANGE;
        } else if (st.equals("failed")) {
            return RED;
        } else if (st.equals("idle") || st.equals("offline")) {
            return GREY;
        }
        return GREEN;
    }

    //! 78 -> "1:18", 5 -> "0:05", null -> "--"
    function fmtClock(min as Number or Null) as String {
        if (min == null || min < 0) {
            return "--";
        }
        return (min / 60).format("%d") + ":" + (min % 60).format("%02d");
    }

    //! Remaining minutes now: cached rem_min minus the time since the sensor was read.
    function remNow(a as Dictionary) as Number or Null {
        var r = num(a, "rem_min");
        var at = Storage.getValue("at");
        if (r == null || !(at instanceof Number)) {
            return r;
        }
        var m = r - (Time.now().value() - at) / 60;
        return m < 0 ? 0 : m;
    }

    //! "16:00" -> as is on 24h watches, "4:00 PM" on 12h ones; anything unparsable is returned unchanged.
    function fmtEnd(e as String) as String {
        if (System.getDeviceSettings().is24Hour) {
            return e;
        }
        var i = e.find(":");
        if (i == null || i < 1) {
            return e;
        }
        var h = (e.substring(0, i) as String).toNumber();
        if (h == null) {
            return e;
        }
        var rest = e.substring(i, e.length()) as String;
        return (h % 12 == 0 ? 12 : h % 12).format("%d") + rest + (h >= 12 ? " PM" : " AM");
    }

    function isPhoneError(code as Number) as Boolean {
        return code == Communications.BLE_CONNECTION_UNAVAILABLE
            || code == Communications.BLE_HOST_TIMEOUT
            || code == Communications.BLE_SERVER_TIMEOUT
            || code == Communications.BLE_QUEUE_FULL;
    }

    //! Short error text for the glance.
    function errShort(code as Number) as String {
        if (code == E_SETTINGS) {
            return str(Rez.Strings.ErrSettingsS);
        } else if (isPhoneError(code)) {
            return str(Rez.Strings.ErrPhoneS);
        } else if (code == 401) {
            return str(Rez.Strings.Err401S);
        } else if (code == 404) {
            return str(Rez.Strings.Err404S);
        }
        return str(Rez.Strings.ErrOtherS) + " " + code;
    }

    //! "71 % · 1:18" while printing, otherwise the Czech state name or a short error.
    function glanceLine() as String {
        var err = error();
        var d = data();
        if (err == E_SETTINGS || (d == null && err != null)) {
            return errShort(err as Number);
        }
        if (d == null) {
            return str(Rez.Strings.Loading);
        }
        var st = stateOf(d);
        var a = attrs(d);
        if (st.equals("running") || st.equals("pause")) {
            var p = num(a, "pct");
            var s = (p != null ? p.format("%d") : "--") + " % · " + fmtClock(num(a, "rem_min"));
            return st.equals("pause") ? str(Rez.Strings.StPause) + " " + s : s;
        }
        return stateName(st);
    }
}

//! One download of the sensor. Stores the result (or the error code), then calls done.
//! Auto mode (empty entity setting): on 404 asks HA once for a sensor whose id ends with "_watch"
//! (the PrintHub integration) and retries with it.
(:glance)
class P2SFetcher {
    private var _done as Method() as Void;
    private var _tried as Boolean = false;

    function initialize(done as Method() as Void) {
        _done = done;
    }

    function start() as Void {
        if (!P2SData.settingsOk()) {
            P2SData.saveErr(P2SData.E_SETTINGS);
            _done.invoke();
            return;
        }
        _tried = false;
        if (P2SData.entity().length() == 0) {
            _tried = true;
            discover();
            return;
        }
        get();
    }

    private function get() as Void {
        Communications.makeWebRequest(P2SData.baseUrl() + "/api/states/" + P2SData.entity(), null, {
            :method => Communications.HTTP_REQUEST_METHOD_GET,
            :headers => {
                "Authorization" => "Bearer " + P2SData.token(),
                "Content-Type" => Communications.REQUEST_CONTENT_TYPE_JSON
            },
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_JSON
        }, method(:onReceive));
    }

    function onReceive(code as Number, data as Dictionary or String or Null) as Void {
        if (code == 404 && !_tried && P2SData.entitySetting().length() == 0) {
            _tried = true;
            discover();
            return;
        }
        if (code == 200 && data instanceof Dictionary) {
            P2SData.save(data);
        } else {
            P2SData.saveErr(code);
        }
        _done.invoke();
    }

    private function discover() as Void {
        var tpl = "{% for s in states.sensor if s.entity_id.endswith('_watch') %}"
            + "{{ s.entity_id }} {% endfor %}";
        Communications.makeWebRequest(P2SData.baseUrl() + "/api/template", {"template" => tpl}, {
            :method => Communications.HTTP_REQUEST_METHOD_POST,
            :headers => {
                "Authorization" => "Bearer " + P2SData.token(),
                "Content-Type" => Communications.REQUEST_CONTENT_TYPE_JSON
            },
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_TEXT_PLAIN
        }, method(:onDiscovered));
    }

    //! First found "sensor.xxx_watch" is cached (first printer wins; set the entity to pick another).
    function onDiscovered(code as Number, data as Dictionary or String or Null) as Void {
        if (code == 200 && data instanceof String) {
            var t = P2SData.trim(data);
            var sp = t.find(" ");
            var e = sp == null ? t : t.substring(0, sp) as String;
            if (e.length() > 7) {
                Storage.setValue("ent", e);
                get();
                return;
            }
        }
        P2SData.saveErr(404);
        _done.invoke();
    }
}
