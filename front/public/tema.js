// Aplica el tema antes de pintar para evitar el destello.
try {
  var t = localStorage.getItem('tema')
  if (t === 'oscuro' || (t !== 'claro' && matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.documentElement.classList.add('dark')
  }
} catch {}
