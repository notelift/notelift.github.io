/* Notelift · Website. Mobiles Menü, Kopfzeile beim Scrollen, dezentes Einblenden, Beispiel
   (Knopf und einmaliger Ablauf). Ohne Skript bleibt alles sichtbar und bedienbar.
   Keine Cookies, kein Speicher, keine Anfragen. */
(function () {
  "use strict";

  var root = document.documentElement;
  root.classList.add("js");

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  var canReveal = !reduceMotion.matches && "IntersectionObserver" in window;
  if (canReveal) {
    root.classList.add("can-reveal");
  }

  function initMenu() {
    var toggle = document.querySelector(".nav-toggle");
    var nav = document.getElementById("hauptnavigation");
    var header = document.querySelector(".site-header");
    if (!toggle || !nav || !header) {
      return;
    }

    function isOpen() {
      return toggle.getAttribute("aria-expanded") === "true";
    }

    // Der Knopf heißt immer „Menü“; ob es offen ist, sagt aria-expanded.
    function setOpen(open) {
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      root.classList.toggle("nav-open", open);
    }

    toggle.addEventListener("click", function () {
      setOpen(!isOpen());
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && isOpen()) {
        setOpen(false);
        toggle.focus();
      }
    });

    nav.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        setOpen(false);
      }
    });

    // Fokus verlässt den Kopf (Tab über den letzten Menüpunkt hinaus): Menü schließen,
    // damit der Fokus nie unter dem Menü verschwindet (WCAG 2.4.11).
    header.addEventListener("focusout", function (event) {
      if (isOpen() && event.relatedTarget && !header.contains(event.relatedTarget)) {
        setOpen(false);
      }
    });

    // Tipp neben das Menü, auch auf den Schleier: schließen.
    document.addEventListener("click", function (event) {
      if (isOpen() && !header.contains(event.target)) {
        setOpen(false);
      }
    });

    var wide = window.matchMedia("(min-width: 900px)");
    var onChange = function () {
      if (wide.matches) {
        setOpen(false);
      }
    };
    if (wide.addEventListener) {
      wide.addEventListener("change", onChange);
    }
  }

  function initHeader() {
    var header = document.querySelector(".site-header");
    var sentinel = document.querySelector(".scroll-sentinel");
    if (!header || !sentinel || !("IntersectionObserver" in window)) {
      return;
    }
    header.classList.add("is-watched");
    new IntersectionObserver(function (entries) {
      header.classList.toggle("is-scrolled", !entries[0].isIntersecting);
    }).observe(sentinel);
  }

  function initReveal() {
    var items = document.querySelectorAll("[data-reveal]");
    if (!canReveal || !items.length) {
      return;
    }
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -6% 0px", threshold: 0.08 }
    );
    items.forEach(function (item) {
      observer.observe(item);
    });
  }

  // „Hinzufügen“ im Beispiel wird ein echter Knopf. Gespeichert wird nichts.
  function initAddButton() {
    var label = document.querySelector("span.demo__add");
    if (!label) {
      return;
    }
    var status = document.querySelector("[data-add-status]");
    var button = document.createElement("button");
    button.type = "button";
    button.className = label.className;
    while (label.firstChild) {
      button.appendChild(label.firstChild);
    }
    label.parentNode.replaceChild(button, label);
    var path = button.querySelector("path");
    var text = button.lastChild;
    var added = false;
    button.addEventListener("click", function () {
      added = !added;
      button.classList.add("is-touched");
      button.classList.toggle("is-added", added);
      if (path) {
        path.setAttribute("d", added ? "M5 12.5l4.5 4.5L19 7.5" : "M12 5v14M5 12h14");
      }
      if (text && text.nodeType === 3) {
        text.nodeValue = added ? "Hinzugefügt" : "Hinzufügen";
      }
      if (status) {
        status.textContent = added ? "Hinzugefügt. Das ist nur ein Beispiel, gespeichert wurde nichts." : "";
      }
    });
  }

  // Das Beispiel läuft einmal ab, wenn es wirklich im Bild ist: erst der Brief, dann die Karte.
  // Auf dem iPhone liegt die Karte unter dem Brief; sie wartet, bis sie selbst zu sehen ist.
  function initDemo() {
    var demo = document.querySelector(".demo");
    if (!demo || !canReveal) {
      return;
    }
    var paper = demo.querySelector(".demo__paper");
    var card = demo.querySelector(".demo__card");
    if (!paper || !card) {
      demo.classList.add("is-visible", "is-arrived", "is-settled");
      return;
    }
    var lead = 1500;
    var startedAt = 0;
    var cardSeen = false;
    var done = false;

    function arrive() {
      demo.classList.add("is-arrived");
    }

    function check() {
      if (done || !startedAt || !cardSeen) {
        return;
      }
      done = true;
      window.setTimeout(arrive, Math.max(0, lead - (Date.now() - startedAt)));
    }

    function start(skipLead) {
      if (startedAt) {
        return;
      }
      demo.classList.add("is-visible");
      startedAt = Date.now() - (skipLead ? lead : 0);
      // Marker: 0,2 s Verzögerung und 1 s Dauer, danach ruhender Zustand.
      window.setTimeout(function () {
        demo.classList.add("is-settled");
      }, 1300);
    }

    // Auslösen, sobald das Element über den unteren Rand hinaus ins Bild ragt; das ist bei
    // jeder Elementhöhe und jeder Vergrößerung erreichbar.
    function watch(target, margin, seen) {
      var observer = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              observer.disconnect();
              seen();
            }
          });
        },
        { threshold: 0, rootMargin: "0px 0px -" + margin + " 0px" }
      );
      observer.observe(target);
    }

    // Tastatur: Der Fokus darf nie auf einem unsichtbaren Knopf landen.
    demo.addEventListener("focusin", function () {
      done = true;
      start(true);
      arrive();
    });

    watch(paper, "35%", function () {
      start(false);
      check();
    });
    watch(card, "15%", function () {
      cardSeen = true;
      // Karte vor dem Brief im Bild (von unten gescrollt, wiederhergestellte Position):
      // ist der Brief schon fast oder ganz aus dem Bild, entfällt die Wartezeit.
      start(paper.getBoundingClientRect().bottom < window.innerHeight * 0.25);
      check();
    });
  }

  function init() {
    initMenu();
    initHeader();
    initReveal();
    initAddButton();
    initDemo();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
