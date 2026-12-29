// Generic "copy to clipboard" button. Two ways to say what it copies:
// - a `[data-copy]` button next to an `<input readonly>`/`<textarea>` in
//   the same .input-group (a schema ID, an IRI, a namespace) — the
//   original, still-default shape;
// - `data-copy-target="<selector>"` naming any other element to read text
//   from instead (a syntax-highlighted <code> block, for example, where
//   there's no input to pair with) — checked first so it takes priority
//   when both could apply.
// Either way, only the button's .copy-label text swaps on click, not its
// full contents, so an icon placed beside the label survives the
// "Copied!" message instead of being wiped out by it.
//
// "Copied!" stays until the next thing the reader does elsewhere (a click
// or a focus move), not for a set time, so nobody has to read it in a
// hurry (WCAG 2.2.3). A hidden status line next to the button says it
// aloud too, since a changed button name is not always read (4.1.3).
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    var source = btn.dataset.copyTarget
      ? document.querySelector(btn.dataset.copyTarget)
      : (function () {
          var group = btn.closest('.input-group');
          return group ? group.querySelector('input, textarea') : null;
        })();
    var label = btn.querySelector('.copy-label') || btn;
    if (!source) return;

    var status = document.createElement('span');
    status.className = 'visually-hidden';
    status.setAttribute('role', 'status');
    btn.insertAdjacentElement('afterend', status);

    var text = label.textContent;
    function reset(event) {
      if (event && btn.contains(event.target)) return;
      label.textContent = text;
      status.textContent = '';
      document.removeEventListener('pointerdown', reset, true);
      document.removeEventListener('focusin', reset, true);
    }
    btn.addEventListener('click', function () {
      var value = 'value' in source ? source.value : source.textContent;
      navigator.clipboard.writeText(value).then(function () {
        label.textContent = 'Copied!';
        // Emptied first so a second copy is announced again.
        status.textContent = '';
        requestAnimationFrame(function () { status.textContent = 'Copied'; });
        document.addEventListener('pointerdown', reset, true);
        document.addEventListener('focusin', reset, true);
      });
    });
  });
});
