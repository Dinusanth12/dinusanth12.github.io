/* Spreadsheet cleaner: the cleaning logic. Pure functions, no network.
   Loaded by tools/clean/index.html (window.Cleaner) and by Node for tests (module.exports). */
(function (root) {
  "use strict";

  var MONTHS = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, sept: 9, oct: 10, nov: 11, dec: 12 };
  var FULL = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"];
  FULL.forEach(function (m, i) { MONTHS[m] = i + 1; });

  /* ---------- reading and writing ---------- */

  function countOutsideQuotes(line, d) {
    var n = 0, q = false;
    for (var i = 0; i < line.length; i++) {
      var c = line[i];
      if (c === '"') q = !q;
      else if (c === d && !q) n++;
    }
    return n;
  }

  // Tab when pasted from Excel or Sheets, otherwise whichever delimiter splits the lines most consistently.
  function detectDelimiter(text) {
    var lines = text.slice(0, 50000).split(/\r\n|\n|\r/).filter(function (l) { return l.trim() !== ""; }).slice(0, 30);
    var best = ",", bestScore = -1;
    ["\t", ",", ";", "|"].forEach(function (d) {
      var counts = lines.map(function (l) { return countOutsideQuotes(l, d); });
      if (!counts.length || counts[0] === 0) return;
      var same = counts.filter(function (c) { return c === counts[0]; }).length / counts.length;
      var score = same * 100 + Math.min(counts[0], 50);
      if (score > bestScore) { bestScore = score; best = d; }
    });
    return best;
  }

  // RFC 4180 reader that accepts any delimiter, quoted fields, doubled quotes and line breaks inside quotes.
  function parse(text, delim) {
    var rows = [], row = [], field = "", q = false, i = 0, n = text.length;
    if (text.charCodeAt(0) === 0xFEFF) i = 1;
    while (i < n) {
      var c = text[i];
      if (q) {
        if (c === '"') {
          if (text[i + 1] === '"') { field += '"'; i += 2; continue; }
          q = false; i++; continue;
        }
        field += c; i++; continue;
      }
      if (c === '"' && field === "") { q = true; i++; continue; }
      if (c === delim) { row.push(field); field = ""; i++; continue; }
      if (c === "\r" || c === "\n") {
        row.push(field); rows.push(row); row = []; field = "";
        if (c === "\r" && text[i + 1] === "\n") i++;
        i++; continue;
      }
      field += c; i++;
    }
    if (field !== "" || row.length) { row.push(field); rows.push(row); }
    var width = rows.reduce(function (w, r) { return Math.max(w, r.length); }, 0);
    rows.forEach(function (r) { while (r.length < width) r.push(""); });
    return rows;
  }

  function toDelimited(rows, delim) {
    var needs = new RegExp('["\\r\\n' + (delim === "\t" ? "\\t" : delim.replace(/[|\\]/g, "\\$&")) + "]|^\\s|\\s$");
    return rows.map(function (r) {
      return r.map(function (v) {
        v = v == null ? "" : String(v);
        return needs.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
      }).join(delim);
    }).join("\r\n");
  }

  /* ---------- recognising values ---------- */

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function fullYear(y) { y = +y; return y < 100 ? (y < 70 ? 2000 + y : 1900 + y) : y; }
  function validDate(y, m, d) {
    if (y < 1900 || y > 2100 || m < 1 || m > 12 || d < 1) return false;
    return d <= new Date(Date.UTC(y, m, 0)).getUTCDate();
  }

  // Returns {iso} for unambiguous dates, {a, b, y} for 03/04/2026 style dates that need a day/month order, or null.
  function readDate(s) {
    var t = s.trim(), m;
    if ((m = t.match(/^(\d{4})[-\/.](\d{1,2})[-\/.](\d{1,2})$/))) {
      return validDate(+m[1], +m[2], +m[3]) ? { iso: m[1] + "-" + pad(+m[2]) + "-" + pad(+m[3]) } : null;
    }
    if ((m = t.match(/^(\d{1,2})[-\/.](\d{1,2})[-\/.](\d{2}|\d{4})$/))) {
      return { a: +m[1], b: +m[2], y: fullYear(m[3]) };
    }
    if ((m = t.match(/^(\d{1,2})(?:st|nd|rd|th)?[\s\-]+([A-Za-z]{3,9})\.?,?[\s\-]+(\d{2}|\d{4})$/))) {
      var mo = MONTHS[m[2].toLowerCase()], y1 = fullYear(m[3]);
      return mo && validDate(y1, mo, +m[1]) ? { iso: y1 + "-" + pad(mo) + "-" + pad(+m[1]) } : null;
    }
    if ((m = t.match(/^([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})$/))) {
      var mo2 = MONTHS[m[1].toLowerCase()], y2 = +m[3];
      return mo2 && validDate(y2, mo2, +m[2]) ? { iso: y2 + "-" + pad(mo2) + "-" + pad(+m[2]) } : null;
    }
    return null;
  }

  function resolveDate(r, dayFirst) {
    if (!r) return null;
    if (r.iso) return r.iso;
    var d = dayFirst ? r.a : r.b, mo = dayFirst ? r.b : r.a;
    return validDate(r.y, mo, d) ? r.y + "-" + pad(mo) + "-" + pad(d) : null;
  }

  // "$1,200.50" -> "1200.50", "(45.00)" -> "-45.00". Returns null when the text is not a plain amount.
  function readNumber(s) {
    var t = s.trim(), neg = false;
    if (/^\(.*\)$/.test(t)) { neg = true; t = t.slice(1, -1).trim(); }
    if (t[0] === "-") { neg = !neg; t = t.slice(1).trim(); }
    t = t.replace(/^(?:CA|US|C|A)?[$€£]\s?/i, "").replace(/\s?(?:CAD|USD)$/i, "");
    if (t[0] === "-") { neg = !neg; t = t.slice(1); }
    if (!/^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$/.test(t)) return null;
    t = t.replace(/,/g, "");
    if (/^0\d/.test(t)) return null;              // leading zero: an ID or code, not an amount
    return (neg && +t !== 0 ? "-" : "") + t;
  }

  var EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
  var NAME_HEADER = /(^|\b)(first|last|full|given|family|sur)?\s*name\b|^name$|\bcity\b|\btown\b/i;
  var NOT_NAME = /company|business|organi[sz]ation|org\b|file|user\s*name|username|product|item/i;

  function titleCase(s) {
    return s.toLowerCase()
      .replace(/(^|[\s\-'’])([a-zà-þ])/g, function (_, p, c) { return p + c.toUpperCase(); })
      .replace(/\bMc([a-z])/g, function (_, c) { return "Mc" + c.toUpperCase(); });
  }
  function shouty(s) { var letters = s.replace(/[^A-Za-zÀ-þ]/g, ""); return letters.length >= 2 && (letters === letters.toUpperCase() || letters === letters.toLowerCase()); }

  /* ---------- cleaning ---------- */

  var DEFAULTS = { header: true, spaces: true, emptyRows: true, emptyCols: true, duplicates: true, dates: true, dayFirst: false, numbers: true, emails: true, names: true };

  function share(values, test) {
    var filled = values.filter(function (v) { return v.trim() !== ""; });
    if (!filled.length) return 0;
    return filled.filter(test).length / filled.length;
  }

  function clean(input, options) {
    var o = {}, k;
    for (k in DEFAULTS) o[k] = DEFAULTS[k];
    for (k in (options || {})) o[k] = options[k];

    var rep = { rowsIn: 0, rowsOut: 0, spaces: 0, emptyRows: 0, emptyCols: 0, duplicates: 0, dates: 0, dateCols: [], unreadDates: 0, numbers: 0, numberCols: [], emails: 0, names: 0 };
    var rows = input.map(function (r) { return { cells: r.slice(), changed: {}, kinds: {}, unread: {} }; });
    var head = o.header && rows.length ? rows.shift() : null;
    rep.rowsIn = rows.length;

    // Every change is tagged with what kind it was; the report counts only rows that survive to the output.
    function set(row, c, v, kind) {
      if (row.cells[c] === v) return false;
      row.cells[c] = v; row.changed[c] = true;
      (row.kinds[c] = row.kinds[c] || {})[kind] = true;
      return true;
    }
    var colKind = {};

    if (o.spaces) {
      (head ? [head] : []).concat(rows).forEach(function (row) {
        row.cells.forEach(function (v, c) {
          var t = v.replace(/[   ]/g, " ").replace(/[ \t]+/g, " ").trim();
          set(row, c, t, "spaces");
        });
      });
    }

    if (o.emptyRows) {
      var before = rows.length;
      rows = rows.filter(function (row) { return row.cells.some(function (v) { return v.trim() !== ""; }); });
      rep.emptyRows = before - rows.length;
    }

    var width = head ? head.cells.length : (rows[0] ? rows[0].cells.length : 0);
    if (o.emptyCols && width) {
      var keep = [];
      for (var c = 0; c < width; c++) {
        var used = (head && head.cells[c].trim() !== "") || rows.some(function (row) { return (row.cells[c] || "").trim() !== ""; });
        if (used) keep.push(c);
      }
      rep.emptyCols = width - keep.length;
      if (rep.emptyCols) {
        var remap = function (row) {
          var ch = {}, kd = {}, un = {};
          keep.forEach(function (oc, nc) { if (row.changed[oc]) ch[nc] = true; if (row.kinds[oc]) kd[nc] = row.kinds[oc]; if (row.unread[oc]) un[nc] = true; });
          row.cells = keep.map(function (oc) { return row.cells[oc]; });
          row.changed = ch; row.kinds = kd; row.unread = un;
        };
        if (head) remap(head);
        rows.forEach(remap);
        width = keep.length;
      }
    }

    for (var col = 0; col < width; col++) {
      var name = head ? head.cells[col] : "Column " + (col + 1);
      var vals = rows.map(function (row) { return row.cells[col] || ""; });

      if (o.emails && share(vals, function (v) { return EMAIL.test(v.trim()); }) >= 0.7) {
        rows.forEach(function (row) { var v = row.cells[col]; if (EMAIL.test(v.trim())) set(row, col, v.trim().toLowerCase(), "emails"); });
        continue;
      }

      if (o.dates) {
        var read = vals.map(readDate);
        var filled = vals.filter(function (v) { return v.trim() !== ""; }).length;
        var hits = read.filter(Boolean).length;
        if (filled && hits / filled >= 0.7) {
          var dayFirst = o.dayFirst;
          if (read.some(function (r) { return r && !r.iso && r.a > 12; })) dayFirst = true;
          else if (read.some(function (r) { return r && !r.iso && r.b > 12; })) dayFirst = false;
          colKind[col] = "dates";
          rows.forEach(function (row, i) {
            if (!row.cells[col].trim()) return;
            var iso = resolveDate(read[i], dayFirst);
            if (iso) set(row, col, iso, "dates");
            else row.unread[col] = true;
          });
          continue;
        }
      }

      if (o.numbers && share(vals, function (v) { return readNumber(v) !== null; }) >= 0.8 &&
          !vals.some(function (v) { return /^0\d/.test(v.trim()); })) {
        colKind[col] = "numbers";
        rows.forEach(function (row) { var v = readNumber(row.cells[col]); if (v !== null) set(row, col, v, "numbers"); });
        continue;
      }

      if (o.names && head && NAME_HEADER.test(name) && !NOT_NAME.test(name)) {
        rows.forEach(function (row) { var v = row.cells[col]; if (shouty(v)) set(row, col, titleCase(v), "names"); });
      }
    }

    if (o.duplicates) {
      var seen = {}, before2 = rows.length;
      rows = rows.filter(function (row) {
        var key = row.cells.map(function (v) { return v.trim().toLowerCase(); }).join("\u0001");
        if (seen[key]) return false;
        seen[key] = true;
        return true;
      });
      rep.duplicates = before2 - rows.length;
    }

    rep.rowsOut = rows.length;
    var used = {};
    rows.forEach(function (row) {
      for (var c in row.kinds) for (var kind in row.kinds[c]) { rep[kind]++; if (colKind[c] === kind) used[c] = true; }
      for (var u in row.unread) rep.unreadDates++;
    });
    for (var uc = 0; uc < width; uc++) if (used[uc]) {
      var label = head ? head.cells[uc] : "Column " + (uc + 1);
      (colKind[uc] === "dates" ? rep.dateCols : rep.numberCols).push(label);
    }
    var out = (head ? [head] : []).concat(rows);
    return { rows: out.map(function (r) { return r.cells; }), changed: out.map(function (r) { return r.changed; }), header: !!head, report: rep };
  }

  var api = { detectDelimiter: detectDelimiter, parse: parse, toDelimited: toDelimited, readDate: readDate, resolveDate: resolveDate, readNumber: readNumber, titleCase: titleCase, clean: clean, DEFAULTS: DEFAULTS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Cleaner = api;
})(this);
