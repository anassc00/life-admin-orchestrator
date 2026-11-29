document.querySelectorAll('input[type="password"]').forEach(input => {
  const wrapper = document.createElement('div');
  wrapper.style.cssText = 'position:relative';
  input.parentNode.insertBefore(wrapper, input); wrapper.appendChild(input);
  input.style.paddingRight = '52px';
  const button = document.createElement('button'); button.type = 'button';
  button.style.cssText = 'position:absolute;right:2px;top:2px;width:44px;height:44px;border:0;background:transparent;color:var(--c-primary-light,#8DB600);cursor:pointer;padding:10px';
  function render() {
    const shown = input.type === 'text';
    button.setAttribute('aria-label', shown ? 'Ocultar contraseña' : 'Mostrar contraseña');
    button.setAttribute('aria-pressed', String(shown));
    button.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>' + (shown ? '<path d="M3 3l18 18"/>' : '') + '</svg>';
  }
  button.addEventListener('click', () => { input.type = input.type === 'password' ? 'text' : 'password'; render(); });
  wrapper.appendChild(button); render();
});
