(function () {
  var container = document.getElementById('days');
  var sections = container.querySelectorAll('.day');

  function setVisible(day, count) {
    day.visible = count;
    for (var i = 0; i < day.rows.length; i++) {
      day.rows[i].hidden = i >= count;
    }
    var hidden = day.rows.length - count;
    day.more.hidden = hidden === 0;
    day.more.textContent = hidden ? '+' + hidden + ' more' : '';
  }

  function fit() {
    var columns = window.getComputedStyle(container).display === 'flex';
    var days = [];
    var i;
    for (i = 0; i < sections.length; i++) {
      var section = sections[i];
      var day = {
        section: section,
        rows: section.querySelectorAll('.event'),
        more: section.querySelector('.more')
      };
      setVisible(day, 0);
      days.push(day);
    }
    var added = true;
    while (added) {
      added = false;
      for (i = 0; i < days.length; i++) {
        var candidate = days[i];
        if (candidate.full || candidate.visible === candidate.rows.length) {
          continue;
        }
        setVisible(candidate, candidate.visible + 1);
        var box = columns ? candidate.section : container;
        if (box.scrollHeight > box.clientHeight) {
          setVisible(candidate, candidate.visible - 1);
          candidate.full = true;
        } else {
          added = true;
        }
      }
    }
  }

  var pending;
  window.addEventListener('resize', function () {
    window.clearTimeout(pending);
    pending = window.setTimeout(fit, 80);
  });
  fit();
}());
