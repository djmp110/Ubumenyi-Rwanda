/* Small extras. Every page still works without JavaScript. */
(function () {
  // Kinyarwanda word sounds: a small "listen" button instead of a whole player
  var listen = function (button, sound) {
    document.querySelectorAll("audio").forEach(function (other) { other.pause(); });
    sound.currentTime = 0;
    sound.play().then(function () { button.classList.remove("failed"); }).catch(function () {
      button.classList.add("failed");
      button.title = "This sound could not be played";
    });
  };
  document.querySelectorAll("audio.say").forEach(function (sound) {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "say-button";
    button.title = "Listen";
    button.setAttribute("aria-label", sound.getAttribute("aria-label") || "Listen");
    button.addEventListener("click", function () { listen(button, sound); });
    sound.hidden = true;
    sound.after(button);
  });

  // Menu on small screens
  var button = document.querySelector(".menu-button");
  var menu = document.getElementById("menu");
  if (button && menu) {
    button.addEventListener("click", function () {
      var open = menu.classList.toggle("open");
      button.setAttribute("aria-expanded", open);
    });
  }

  // Dropdown lists in the menus: one open at a time, closed by Escape or a click
  // somewhere else, and kept inside the screen
  var groups = document.querySelectorAll("details.drop");
  function closeGroups(except) {
    groups.forEach(function (group) { if (group !== except) group.open = false; });
  }
  groups.forEach(function (group) {
    group.addEventListener("toggle", function () {
      if (!group.open) return;
      closeGroups(group);
      group.classList.remove("flip");
      var list = group.querySelector("ul").getBoundingClientRect();
      if (list.right > document.documentElement.clientWidth - 4) group.classList.add("flip");
    });
  });
  document.addEventListener("click", function (event) {
    if (!event.target.closest("details.drop")) closeGroups();
  });
  document.addEventListener("keydown", function (event) {
    var group = event.key === "Escape" && document.querySelector("details.drop[open]");
    if (group) { group.open = false; group.querySelector("summary").focus(); }
  });

  // Ask before deleting
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  // Word card on the home page
  var data = document.getElementById("card-phrases");
  var card = document.getElementById("word-card");
  if (data && card) {
    var phrases = JSON.parse(data.textContent);
    var index = 0;
    var word = card.querySelector(".word");
    var answer = card.querySelector(".answer");
    var show = card.querySelector("[data-show]");
    var next = card.querySelector("[data-next]");
    var speaker = card.querySelector("[data-card-sound]");
    var player = new Audio();
    var showSpeaker = function () { speaker.hidden = !phrases[index].sound; };
    speaker.addEventListener("click", function () {
      player.src = phrases[index].sound;
      listen(speaker, player);
    });
    if (phrases.length) {
      showSpeaker();
      show.hidden = next.hidden = false;
      answer.textContent = "";
      show.addEventListener("click", function () {
        answer.textContent = phrases[index].english;
      });
      next.addEventListener("click", function () {
        index = (index + 1) % phrases.length;
        word.textContent = phrases[index].kinyarwanda;
        answer.textContent = "";
        showSpeaker();
      });
    }
  }

  // Flashcards
  var deck = document.querySelector("[data-deck]");
  if (deck) {
    var cards = Array.prototype.slice.call(deck.querySelectorAll(".flash"));
    var position = 0;
    var counter = deck.querySelector("[data-counter]");
    var draw = function () {
      cards.forEach(function (item, number) {
        item.closest("[data-card]").hidden = number !== position;
        item.setAttribute("aria-pressed", "false");
      });
      counter.textContent = "Card " + (position + 1) + " of " + cards.length;
    };
    cards.forEach(function (item) {
      item.addEventListener("click", function () {
        item.setAttribute("aria-pressed", item.getAttribute("aria-pressed") !== "true");
      });
    });
    deck.querySelector("[data-controls]").hidden = false;
    deck.querySelector("[data-back]").addEventListener("click", function () {
      position = (position - 1 + cards.length) % cards.length; draw();
    });
    deck.querySelector("[data-forward]").addEventListener("click", function () {
      position = (position + 1) % cards.length; draw();
    });
    deck.querySelector("[data-shuffle]").addEventListener("click", function () {
      for (var i = cards.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var keep = cards[i]; cards[i] = cards[j]; cards[j] = keep;
      }
      position = 0; draw();
    });
    if (cards.length) draw();
  }
})();
