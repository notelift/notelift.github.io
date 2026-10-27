/* Notelift · Website. Mobiles Menü, Kopfzeile beim Scrollen, dezentes Einblenden.
   Ohne Skript bleibt alles sichtbar und bedienbar. Keine Cookies, kein Speicher, keine Anfragen. */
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

  function init() {
    initMenu();
    initHeader();
    initReveal();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
