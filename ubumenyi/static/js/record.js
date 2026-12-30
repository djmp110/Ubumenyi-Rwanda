/* Record one word with the microphone and put it in the form as a WAV file, which every
   phone and computer can play. Without this script you can still choose a file. */
(function () {
  var box = document.querySelector("[data-recorder]");
  var input = document.querySelector('input[type="file"][name="audio"]');
  var Context = window.AudioContext || window.webkitAudioContext;
  if (!box || !input || !Context || !window.OfflineAudioContext || !window.MediaRecorder ||
      !window.DataTransfer || !navigator.mediaDevices) return;

  var RATE = 22050;       // samples a second: clear for speech, small to download
  var LONGEST = 10000;    // stop by itself after ten seconds
  var start = box.querySelector("[data-record]");
  var stop = box.querySelector("[data-stop]");
  var state = box.querySelector("[data-state]");
  var preview = box.querySelector("[data-preview]");
  var recorder = null;
  var timer = null;
  box.hidden = false;

  var say = function (text) { state.textContent = text; };
  var waiting = function () { start.hidden = false; stop.hidden = true; };

  // The loudest point of the recording.
  var loudest = function (samples) {
    var peak = 0;
    for (var i = 0; i < samples.length; i++) peak = Math.max(peak, Math.abs(samples[i]));
    return peak;
  };

  // Cut the silence before and after the word, and make quiet voices loud enough.
  var tidy = function (samples) {
    var peak = loudest(samples);
    if (peak < 0.02) return null;
    var limit = Math.max(0.02, peak * 0.08);
    var first = 0;
    var last = samples.length - 1;
    while (first < last && Math.abs(samples[first]) < limit) first++;
    while (last > first && Math.abs(samples[last]) < limit) last--;
    var margin = Math.round(RATE * 0.12);
    var word = samples.slice(Math.max(0, first - margin), Math.min(samples.length, last + margin));
    var gain = Math.min(0.9 / peak, 4);
    for (var i = 0; i < word.length; i++) word[i] *= gain;
    return word;
  };

  var wave = function (samples) {
    var view = new DataView(new ArrayBuffer(44 + samples.length * 2));
    var text = function (at, value) {
      for (var i = 0; i < value.length; i++) view.setUint8(at + i, value.charCodeAt(i));
    };
    text(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); text(8, "WAVE");
    text(12, "fmt "); view.setUint32(16, 16, true); view.setUint16(20, 1, true);
    view.setUint16(22, 1, true); view.setUint32(24, RATE, true);
    view.setUint32(28, RATE * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
    text(36, "data"); view.setUint32(40, samples.length * 2, true);
    for (var i = 0; i < samples.length; i++) {
      var value = Math.max(-1, Math.min(1, samples[i]));
      view.setInt16(44 + i * 2, value * 32767, true);
    }
    return view.buffer;
  };

  var finish = function (blob) {
    say("Preparing the sound...");
    var context = new Context();
    blob.arrayBuffer().then(function (data) {
      return context.decodeAudioData(data);
    }).then(function (sound) {
      var small = new OfflineAudioContext(1, Math.max(1, Math.ceil(sound.duration * RATE)), RATE);
      var source = small.createBufferSource();
      source.buffer = sound;
      source.connect(small.destination);
      source.start();
      return small.startRendering();
    }).then(function (sound) {
      context.close();
      var word = tidy(sound.getChannelData(0));
      if (!word) {
        say("We heard almost nothing. Come closer to the microphone and try again.");
        return;
      }
      var file = new File([wave(word)], "word.wav", { type: "audio/wav" });
      var holder = new DataTransfer();
      holder.items.add(file);
      input.files = holder.files;
      preview.src = URL.createObjectURL(file);
      preview.hidden = false;
      start.textContent = "Record again";
      say("Listen. If it sounds right, press Save. If not, record again.");
    }).catch(function () {
      say("That recording could not be read. Please try again.");
    });
  };

  var end = function () {
    clearTimeout(timer);
    if (recorder && recorder.state === "recording") recorder.stop();
    waiting();
  };

  stop.addEventListener("click", end);
  start.addEventListener("click", function () {
    input.value = "";
    preview.hidden = true;
    navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
      var parts = [];
      recorder = new MediaRecorder(stream);
      recorder.addEventListener("dataavailable", function (event) { parts.push(event.data); });
      recorder.addEventListener("stop", function () {
        stream.getTracks().forEach(function (track) { track.stop(); });
        finish(new Blob(parts, { type: recorder.mimeType }));
      });
      recorder.start();
      start.hidden = true;
      stop.hidden = false;
      say("Recording... say the word, then press stop.");
      timer = setTimeout(end, LONGEST);
    }).catch(function () {
      waiting();
      say("The microphone could not be used. Allow it in your browser, or choose a file below.");
    });
  });
})();
