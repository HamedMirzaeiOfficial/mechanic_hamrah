(function () {
  'use strict';

  var FA = '۰۱۲۳۴۵۶۷۸۹';

  function toFaDigits(value) {
    return String(value == null ? '' : value).replace(/\d/g, function (d) {
      return FA[Number(d)];
    });
  }

  function mhFormatFaNumber(value) {
    if (window.mhPersianDigits && typeof window.mhPersianDigits.toPersian === 'function') {
      var num = Number(value);
      if (!Number.isFinite(num)) {
        return window.mhPersianDigits.toPersian(value);
      }
      var negative = num < 0;
      var digits = String(Math.trunc(Math.abs(num)));
      var grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
      return (negative ? '-' : '') + window.mhPersianDigits.toPersian(grouped);
    }

    var fallbackNum = Number(value);
    if (!Number.isFinite(fallbackNum)) return toFaDigits(value);
    var isNegative = fallbackNum < 0;
    var raw = String(Math.trunc(Math.abs(fallbackNum)));
    var withCommas = raw.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return (isNegative ? '-' : '') + toFaDigits(withCommas);
  }

  window.mhFormatFaNumber = mhFormatFaNumber;
})();
