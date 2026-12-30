/* Saving chapters for reading without internet, and printing certificates.
   Only public copies of chapters are saved: never a page with your name or data. */
(function () {
  var print = document.querySelector("[data-print]");
  if (print) {
    print.hidden = false;
    print.addEventListener("click", function () { window.print(); });
  }

  if (!("serviceWorker" in navigator) || !window.caches) return;
  navigator.serviceWorker.register("/sw.js").catch(function () {});

  var SAVED = "ubumenyi-saved";
  var button = document.querySelector("[data-save-offline]");
  var status = document.querySelector("[data-offline-status]");

  if (button) {
    var page = button.dataset.page;
    button.hidden = false;
    caches.open(SAVED).then(function (cache) {
      return cache.match(page);
    }).then(function (found) {
      if (found) button.textContent = "Saved for offline. Save again";
    });
    button.addEventListener("click", function () {
      status.textContent = "Saving...";
      caches.open(SAVED).then(function (cache) {
        // The copy holds nothing about you. It is kept under the chapter address.
        // If you are no longer logged in, stop: never save the login page as a chapter.
        return fetch(button.dataset.saveOffline, { redirect: "error" }).then(function (response) {
          if (!response.ok) throw new Error("not saved");
          return cache.put(page, response);
        }).then(function () {
          var files = [button.dataset.audio, button.dataset.picture]
            .concat((button.dataset.sounds || "").split(" ")).filter(Boolean);
          return Promise.all(files.map(function (file) {
            return fetch(file, { redirect: "error" }).then(function (response) {
              if (response.ok) return cache.put(file, response);
            });
          }));
        });
      }).then(function () {
        status.textContent = "Saved. You can read this chapter without internet. " +
          "Videos, books, quizzes and notes still need internet.";
        button.textContent = "Saved for offline. Save again";
      }).catch(function () {
        status.textContent = "Could not save. Check your internet connection and try again.";
      });
    });
  }

  var list = document.querySelector("[data-saved]");
  if (list) {
    caches.open(SAVED).then(function (cache) {
      return cache.keys().then(function (requests) {
        var pages = requests.filter(function (r) { return r.url.indexOf("/learn/") !== -1; });
        if (!pages.length) return;
        return Promise.all(pages.map(function (request) {
          return cache.match(request).then(function (response) { return response.text(); })
            .then(function (html) {
              var title = new DOMParser().parseFromString(html, "text/html").querySelector("h1");
              var item = document.createElement("li");
              var link = document.createElement("a");
              link.href = new URL(request.url).pathname;
              link.textContent = title ? title.textContent : link.href;
              item.appendChild(link);
              return item;
            });
        })).then(function (items) {
          list.textContent = "";
          items.forEach(function (item) { list.appendChild(item); });
        });
      });
    });
  }
})();
