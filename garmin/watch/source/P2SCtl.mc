import Toybox.Attention;
import Toybox.Communications;
import Toybox.Lang;
import Toybox.System;
import Toybox.Timer;
import Toybox.WatchUi;

//! App-wide controller (one instance): 30 s refresh, notices, printer commands.
//! Uses a single 1 s heartbeat timer (the number of timers per app is limited).
class P2SCtl {
    private static var _inst as P2SCtl or Null = null;

    static function get() as P2SCtl {
        var i = _inst;
        if (i == null) {
            i = new P2SCtl();
            _inst = i;
        }
        return i;
    }

    var noticeText as String or Null = null;
    var noticeOk as Boolean = true;
    private var _fetcher as P2SFetcher;
    private var _timer as Timer.Timer or Null = null;
    private var _beat as Number = 0;
    private var _noticeUntil as Number = 0;
    private var _laterAt as Number = 0;

    function initialize() {
        _fetcher = new P2SFetcher(method(:onFetched));
    }

    function start() as Void {
        if (_timer == null) {
            var t = new Timer.Timer();
            t.start(method(:onBeat), 1000, true);
            _timer = t;
        }
        _beat = 0;
        refresh();
    }

    function refresh() as Void {
        _beat = 0;
        _fetcher.start();
    }

    function onFetched() as Void {
        WatchUi.requestUpdate();
    }

    function onBeat() as Void {
        var now = System.getTimer();
        _beat++;
        if (_beat >= 30) {
            refresh();
        }
        if (_laterAt != 0 && now >= _laterAt) {
            _laterAt = 0;
            refresh();
        }
        if (noticeText != null && now >= _noticeUntil) {
            noticeText = null;
            WatchUi.requestUpdate();
        }
    }

    function notice(msg as String, ok as Boolean) as Void {
        noticeText = msg;
        noticeOk = ok;
        _noticeUntil = System.getTimer() + 4000;
        if (Attention has :vibrate) {
            Attention.vibrate([new Attention.VibeProfile(ok ? 60 : 100, ok ? 250 : 600)]);
        }
        WatchUi.requestUpdate();
    }

    //! kind: :pause, :resume, :stop, :light; the entity comes from attributes.ents.
    function act(kind as Symbol) as Void {
        var ents = P2SData.dict(P2SData.attrs(P2SData.data()), "ents");
        var key = "pause";
        var service = "button/press";
        var okMsg = P2SData.str(Rez.Strings.NoPaused);
        if (kind == :resume) {
            key = "resume";
            okMsg = P2SData.str(Rez.Strings.NoResumed);
        } else if (kind == :stop) {
            key = "stop";
            okMsg = P2SData.str(Rez.Strings.NoStopped);
        } else if (kind == :light) {
            key = "light";
            service = "light/toggle";
            okMsg = P2SData.str(Rez.Strings.NoLight);
        }
        var ent = P2SData.text(ents, key);
        if (ent.length() == 0 || !P2SData.settingsOk()) {
            notice(P2SData.str(Rez.Strings.NoFail), false);
            return;
        }
        new P2SCall(okMsg, method(:onCallDone)).post(service, ent);
    }

    function onCallDone() as Void {
        _laterAt = System.getTimer() + 2500;  // the sensor catches up with the printer shortly
    }
}

//! One POST to /api/services/<domain>/<service> with {"entity_id": ...}.
class P2SCall {
    private var _okMsg as String;
    private var _done as Method() as Void;

    function initialize(okMsg as String, done as Method() as Void) {
        _okMsg = okMsg;
        _done = done;
    }

    function post(service as String, entity as String) as Void {
        Communications.makeWebRequest(P2SData.baseUrl() + "/api/services/" + service,
            {"entity_id" => entity}, {
                :method => Communications.HTTP_REQUEST_METHOD_POST,
                :headers => {
                    "Authorization" => "Bearer " + P2SData.token(),
                    "Content-Type" => Communications.REQUEST_CONTENT_TYPE_JSON
                },
                :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_TEXT_PLAIN
            }, method(:onReceive));
    }

    function onReceive(code as Number, data as Dictionary or String or Null) as Void {
        if (code == 200 || code == 201 || code == -400) { // -400: HA answered 200 with a JSON array the watch cannot parse; the call already ran
            P2SCtl.get().notice(_okMsg, true);
        } else {
            P2SCtl.get().notice(P2SData.str(Rez.Strings.NoFail) + " (" + code + ")", false);
        }
        _done.invoke();
    }
}
