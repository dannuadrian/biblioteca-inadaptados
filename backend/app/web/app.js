// Biblioteca Inadaptados · front sin build.
// Solo usa lo que dice docs/contrato-api.md, con rutas relativas (mismo origen que la API).
'use strict';

const TAM_PAGINA = 10;
const CLAVE_TOKEN = 'token';
const CLAVE_CORREO = 'correo';

const $ = (id) => document.getElementById(id);

const estado = {
  autores: [],
  editoriales: [],
  referencias: null,          // promesa de GET /autores + GET /editoriales
  catalogo: { pagina: 0, autorId: '' },
  panel: { pagina: 0 },
  libroEnEdicion: null,       // id del libro que se edita, o null si es alta
  libroABorrar: null,
  avisoLogin: null,           // aviso que se muestra al volver a iniciar sesión tras un 401
  turnos: { catalogo: 0, detalle: 0, panel: 0 },
  primeraVista: true,
};

// ---------------------------------------------------------------- sesión

const token = () => sessionStorage.getItem(CLAVE_TOKEN);

function guardarSesion(accessToken, correo) {
  sessionStorage.setItem(CLAVE_TOKEN, accessToken);
  sessionStorage.setItem(CLAVE_CORREO, correo);
}

function borrarSesion() {
  sessionStorage.removeItem(CLAVE_TOKEN);
  sessionStorage.removeItem(CLAVE_CORREO);
}

// La API contestó 401 en una ruta con token: se vuelve a iniciar sesión con un aviso.
function sesionVencida(error) {
  borrarSesion();
  const sinToken = error.detail === 'Not authenticated';
  estado.avisoLogin = {
    titulo: sinToken ? 'Necesitas iniciar sesión.' : 'Tu sesión venció.',
    texto: sinToken
      ? 'Entra para seguir; el último cambio no se guardó.'
      : 'Las sesiones no se renuevan. Vuelve a entrar; el último cambio no se guardó.',
    detalle: 'Error 401 · ' + error.detail,
  };
  const dialogo = $('dialogo-baja');
  if (dialogo.open) dialogo.close();
  cerrarFormulario();
  irA('#/login');
}

// ---------------------------------------------------------------- API

class ErrorDeApi extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : 'Datos inválidos');
    this.status = status;
    this.detail = detail;     // texto en 400/401/404/409, lista en 422
    this.manejado = false;    // true cuando ya se atendió (401 → login)
  }
}

async function pedir(ruta, { metodo = 'GET', json, formulario, conToken = false } = {}) {
  const encabezados = {};
  let cuerpo;
  if (json !== undefined) {
    encabezados['Content-Type'] = 'application/json';
    cuerpo = JSON.stringify(json);
  }
  if (formulario !== undefined) cuerpo = formulario;   // URLSearchParams → x-www-form-urlencoded
  if (conToken && token()) encabezados.Authorization = 'Bearer ' + token();

  let respuesta;
  try {
    respuesta = await fetch(ruta, { method: metodo, headers: encabezados, body: cuerpo });
  } catch {
    throw new ErrorDeApi(0, 'No se pudo conectar con la API. Revisa que esté en línea.');
  }
  if (respuesta.status === 204) return null;

  let datos = null;
  try { datos = await respuesta.json(); } catch { datos = null; }
  if (!respuesta.ok) {
    const detalle = datos && datos.detail !== undefined
      ? datos.detail
      : 'La API respondió ' + respuesta.status + '.';
    const error = new ErrorDeApi(respuesta.status, detalle);
    if (respuesta.status === 401 && conToken) {
      error.manejado = true;
      sesionVencida(error);
    }
    throw error;
  }
  return datos;
}

// Un elemento de un 422 en palabras de persona; si no se conoce el tipo, el msg de la API tal cual.
function mensaje422(error, propios = {}) {
  const campo = error.loc[error.loc.length - 1];
  if (propios[campo] && propios[campo][error.type]) return propios[campo][error.type];
  const ctx = error.ctx || {};
  switch (error.type) {
    case 'missing': return 'Este campo es obligatorio.';
    case 'string_too_short': return 'No puede quedar vacío.';
    case 'string_too_long': return 'Puede tener hasta ' + ctx.max_length + ' caracteres.';
    case 'value_error': return error.msg.replace(/^Value error, /, '') + '.';
    case 'greater_than_equal': return 'Debe ser mayor o igual que ' + ctx.ge + '.';
    case 'less_than_equal': return 'Debe ser menor o igual que ' + ctx.le + '.';
    case 'int_parsing':
    case 'int_type': return 'Debe ser un número entero.';
    default: return error.msg;
  }
}

// Texto de un error para mostrarlo en un aviso general.
function textoDeError(error) {
  if (Array.isArray(error.detail)) {
    return error.detail.map((e) => e.loc.slice(1).join('.') + ': ' + mensaje422(e)).join(' ');
  }
  return error.status ? 'Error ' + error.status + ' · ' + error.detail : error.detail;
}

function cargarReferencias() {
  if (!estado.referencias) {
    estado.referencias = Promise.all([pedir('/autores'), pedir('/editoriales')])
      .then(([autores, editoriales]) => {
        const porNombre = (a, b) => a.nombre.localeCompare(b.nombre, 'es');
        estado.autores = autores.slice().sort(porNombre);
        estado.editoriales = editoriales.slice().sort(porNombre);
        llenarSelects();
      })
      .catch((error) => { estado.referencias = null; throw error; });
  }
  return estado.referencias;
}

function nombreDe(lista, id) {
  const encontrado = lista.find((x) => x.id === id);
  return encontrado ? encontrado.nombre : 'id ' + id;
}

function llenarSelect(select, lista, primera) {
  const valor = select.value;
  select.replaceChildren(new Option(primera, ''));
  for (const x of lista) select.append(new Option(x.nombre, String(x.id)));
  select.value = valor;
}

function llenarSelects() {
  llenarSelect($('filtro-autor'), estado.autores, 'Todos los autores');
  $('filtro-autor').value = estado.catalogo.autorId;
  llenarSelect($('f-autor'), estado.autores, 'Elige un autor');
  llenarSelect($('f-editorial'), estado.editoriales, 'Elige una editorial');
}

// ---------------------------------------------------------------- utilidades de vista

function mostrar(elemento, visible) { elemento.hidden = !visible; }

function crear(etiqueta, clase, texto) {
  const el = document.createElement(etiqueta);
  if (clase) el.className = clase;
  if (texto !== undefined) el.textContent = texto;
  return el;
}

function textoPagina(pagina, cantidad) {
  if (!cantidad) return 'Página ' + (pagina + 1);
  const desde = pagina * TAM_PAGINA + 1;
  return 'Página ' + (pagina + 1) + ' · libros ' + desde + '–' + (desde + cantidad - 1);
}

function irA(hash) {
  if (location.hash === hash) mostrarRuta();
  else location.hash = hash;
}

function errorEnCampo(idCampo, idError, mensaje) {
  $(idCampo).setAttribute('aria-invalid', 'true');
  $(idError).textContent = mensaje;
  mostrar($(idError), true);
}

function limpiarErrorDeCampo(idCampo, idError) {
  $(idCampo).setAttribute('aria-invalid', 'false');
  $(idError).textContent = '';
  mostrar($(idError), false);
}

// Aviso rojo con un título en negritas y un texto.
function mostrarAlerta(caja, titulo, texto) {
  caja.replaceChildren();
  const span = crear('span');
  if (titulo) span.append(crear('strong', '', titulo), ' ');
  if (texto) span.append(texto);
  caja.append(span);
  mostrar(caja, true);
}

// ---------------------------------------------------------------- rutas

function leerRuta() {
  const ruta = location.hash.replace(/^#/, '') || '/';
  const libro = ruta.match(/^\/libros\/(\d+)$/);
  if (libro) return { vista: 'detalle', id: Number(libro[1]) };
  if (ruta === '/login') return { vista: 'login' };
  if (ruta === '/panel') return { vista: 'panel' };
  return { vista: 'catalogo' };
}

const VISTAS = ['catalogo', 'detalle', 'login', 'panel'];

function mostrarRuta() {
  const ruta = leerRuta();
  if (ruta.vista === 'panel' && !token()) { irA('#/login'); return; }
  if (ruta.vista === 'login' && token()) { irA('#/panel'); return; }
  if (ruta.vista !== 'login') estado.avisoLogin = null;

  document.title = 'Biblioteca Inadaptados';
  for (const vista of VISTAS) mostrar($('vista-' + vista), vista === ruta.vista);
  actualizarNavegacion(ruta.vista);
  window.scrollTo(0, 0);

  const enfocar = !estado.primeraVista;
  estado.primeraVista = false;
  if (ruta.vista === 'catalogo') { cargarCatalogo(); if (enfocar) $('t-catalogo').focus(); }
  if (ruta.vista === 'detalle') cargarDetalle(ruta.id, enfocar);
  if (ruta.vista === 'login') { prepararLogin(); if (enfocar) $('t-login').focus(); }
  if (ruta.vista === 'panel') { cargarPanel(); if (enfocar) $('t-panel').focus(); }
}

function actualizarNavegacion(vista) {
  const conSesion = !!token();
  mostrar($('nav-panel'), conSesion);
  mostrar($('nav-correo'), conSesion);
  mostrar($('boton-salir'), conSesion);
  mostrar($('nav-login'), !conSesion);
  $('nav-correo').textContent = conSesion ? sessionStorage.getItem(CLAVE_CORREO) || '' : '';

  marcarActual($('nav-catalogo'), vista === 'catalogo' || vista === 'detalle');
  marcarActual($('nav-panel'), vista === 'panel');
}

function marcarActual(enlace, actual) {
  if (actual) enlace.setAttribute('aria-current', 'page');
  else enlace.removeAttribute('aria-current');
}

// ---------------------------------------------------------------- catálogo

const PARTES_CATALOGO = ['cat-cargando', 'cat-lista', 'cat-vacio', 'cat-autor-vacio', 'cat-sin-resultados', 'cat-error'];

function mostrarParteCatalogo(id) {
  for (const parte of PARTES_CATALOGO) mostrar($(parte), parte === id);
}

async function cargarCatalogo() {
  const turno = ++estado.turnos.catalogo;
  const { pagina, autorId } = estado.catalogo;
  mostrarParteCatalogo('cat-cargando');
  $('cat-anterior').disabled = true;
  $('cat-siguiente').disabled = true;
  $('cat-pagina-texto').textContent = textoPagina(pagina, 0);

  let libros;
  try {
    await cargarReferencias();
    const consulta = new URLSearchParams({ skip: pagina * TAM_PAGINA, limit: TAM_PAGINA });
    if (autorId) consulta.set('autor_id', autorId);
    libros = await pedir('/libros?' + consulta);
  } catch (error) {
    if (turno !== estado.turnos.catalogo) return;
    mostrarAlerta($('cat-error'), 'No se pudieron cargar los libros.', textoDeError(error));
    mostrarParteCatalogo('cat-error');
    mostrar($('cat-paginacion'), true);
    $('cat-anterior').disabled = pagina === 0;
    return;
  }
  if (turno !== estado.turnos.catalogo) return;

  const lista = $('cat-lista');
  lista.replaceChildren();
  for (const libro of libros) {
    const tarjeta = crear('a', 'tarjeta-libro');
    tarjeta.href = '#/libros/' + libro.id;
    tarjeta.append(
      crear('span', 'titulo', libro.nombre),
      crear('span', 'autor', nombreDe(estado.autores, libro.autor_id)),
      crear('span', 'editorial', nombreDe(estado.editoriales, libro.editorial_id)),
    );
    const item = crear('li');
    item.append(tarjeta);
    lista.append(item);
  }

  let parte = 'cat-lista';
  if (!libros.length) {
    if (pagina > 0) parte = 'cat-sin-resultados';
    else if (autorId) parte = 'cat-autor-vacio';
    else parte = 'cat-vacio';
  }
  mostrarParteCatalogo(parte);
  $('cat-autor-nombre').textContent = autorId ? nombreDe(estado.autores, Number(autorId)) : '';
  $('boton-volver-pagina').textContent = 'Volver a la página ' + pagina;

  mostrar($('cat-paginacion'), parte !== 'cat-vacio' && parte !== 'cat-autor-vacio');
  $('cat-anterior').disabled = pagina === 0;
  // La API no da un total: si llegan menos de 10, ya no hay siguiente página.
  $('cat-siguiente').disabled = libros.length < TAM_PAGINA;
  $('cat-pagina-texto').textContent = textoPagina(pagina, libros.length);
}

function cambiarPaginaCatalogo(delta) {
  estado.catalogo.pagina = Math.max(0, estado.catalogo.pagina + delta);
  cargarCatalogo();
}

// ---------------------------------------------------------------- detalle

async function cargarDetalle(id, enfocar) {
  const turno = ++estado.turnos.detalle;
  mostrar($('det-cargando'), true);
  mostrar($('det-libro'), false);
  mostrar($('det-error'), false);

  let libro;
  try {
    await cargarReferencias();
    libro = await pedir('/libros/' + id);
  } catch (error) {
    if (turno !== estado.turnos.detalle) return;
    mostrar($('det-cargando'), false);
    $('det-error-codigo').textContent = textoDeError(error);
    if (error.status === 404) {
      $('det-error-titulo').textContent = 'Este libro no existe';
      $('det-error-texto').textContent = 'Puede que lo hayan dado de baja o que el enlace esté mal escrito.';
    } else {
      $('det-error-titulo').textContent = 'No se pudo cargar el libro';
      $('det-error-texto').textContent = 'Inténtalo de nuevo en un momento.';
    }
    mostrar($('det-error'), true);
    if (enfocar) $('det-error-titulo').focus();
    return;
  }
  if (turno !== estado.turnos.detalle) return;

  $('det-id').textContent = 'Libro N.º ' + libro.id;
  $('t-libro').textContent = libro.nombre;
  $('det-autor').textContent = nombreDe(estado.autores, libro.autor_id);
  $('det-editorial').textContent = nombreDe(estado.editoriales, libro.editorial_id);
  document.title = libro.nombre + ' · Biblioteca Inadaptados';
  mostrar($('det-cargando'), false);
  mostrar($('det-libro'), true);
  if (enfocar) $('t-libro').focus();
}

// ---------------------------------------------------------------- iniciar sesión

function prepararLogin() {
  const aviso = estado.avisoLogin;
  mostrar($('login-aviso'), !!aviso);
  if (aviso) {
    $('login-aviso-titulo').textContent = aviso.titulo;
    $('login-aviso-texto').textContent = aviso.texto;
    $('login-aviso-detalle').textContent = aviso.detalle;
  }
  mostrar($('login-error'), false);
  limpiarErrorDeCampo('correo', 'err-correo');
  limpiarErrorDeCampo('contrasena', 'err-contrasena');
}

const MENSAJES_LOGIN = {
  username: { missing: 'Escribe tu correo.' },
  password: { missing: 'Escribe tu contraseña.' },
};

async function enviarLogin(evento) {
  evento.preventDefault();
  mostrar($('login-error'), false);
  limpiarErrorDeCampo('correo', 'err-correo');
  limpiarErrorDeCampo('contrasena', 'err-contrasena');

  const correo = $('correo').value.trim();
  const contrasena = $('contrasena').value;
  const formulario = new URLSearchParams();
  if (correo) formulario.set('username', correo);
  if (contrasena) formulario.set('password', contrasena);

  $('boton-entrar').disabled = true;
  try {
    const respuesta = await pedir('/login', { metodo: 'POST', formulario });
    guardarSesion(respuesta.access_token, correo);
    estado.avisoLogin = null;
    $('form-login').reset();
    estado.panel.pagina = 0;
    irA('#/panel');
  } catch (error) {
    if (error.status === 422 && Array.isArray(error.detail)) {
      const otros = [];
      for (const e of error.detail) {
        const campo = e.loc[e.loc.length - 1];
        if (campo === 'username') errorEnCampo('correo', 'err-correo', mensaje422(e, MENSAJES_LOGIN));
        else if (campo === 'password') errorEnCampo('contrasena', 'err-contrasena', mensaje422(e, MENSAJES_LOGIN));
        else otros.push(e);
      }
      if (otros.length) mostrarAlerta($('login-error'), 'No se pudo entrar.', textoDeError({ detail: otros }));
    } else if (error.status === 401) {
      mostrarAlerta($('login-error'), error.detail + '.', 'Revisa que estén bien escritos e inténtalo de nuevo.');
      $('contrasena').value = '';
    } else {
      mostrarAlerta($('login-error'), 'No se pudo entrar.', textoDeError(error));
    }
  } finally {
    $('boton-entrar').disabled = false;
  }
}

function cerrarSesion() {
  borrarSesion();
  cerrarFormulario();
  irA('#/');
}

// ---------------------------------------------------------------- panel

function filaDeMensaje(clase, contenido) {
  const fila = crear('tr', clase);
  const celda = crear('td');
  celda.colSpan = 5;
  celda.append(...contenido);
  fila.append(celda);
  return fila;
}

async function cargarPanel() {
  const turno = ++estado.turnos.panel;
  const pagina = estado.panel.pagina;
  const filas = $('panel-filas');
  filas.replaceChildren(filaDeMensaje('fila-cargando', ['Cargando libros…']));
  for (let i = 0; i < 5; i++) {
    const fila = crear('tr', 'fila-esqueleto');
    fila.setAttribute('aria-hidden', 'true');
    for (let j = 0; j < 5; j++) { const celda = crear('td'); celda.append(crear('div')); fila.append(celda); }
    filas.append(fila);
  }
  $('panel-anterior').disabled = true;
  $('panel-siguiente').disabled = true;
  $('panel-pagina-texto').textContent = textoPagina(pagina, 0);

  let libros;
  try {
    await cargarReferencias();
    libros = await pedir('/libros?' + new URLSearchParams({ skip: pagina * TAM_PAGINA, limit: TAM_PAGINA }));
  } catch (error) {
    if (turno !== estado.turnos.panel) return;
    const alerta = crear('div', 'alerta-error');
    alerta.setAttribute('role', 'alert');
    mostrarAlerta(alerta, 'No se pudieron cargar los libros.', textoDeError(error));
    filas.replaceChildren(filaDeMensaje('fila-error', [alerta]));
    $('panel-anterior').disabled = pagina === 0;
    return;
  }
  if (turno !== estado.turnos.panel) return;

  filas.replaceChildren();
  for (const libro of libros) {
    const fila = crear('tr');
    const acciones = crear('div', 'acciones');
    const editar = crear('button', 'boton-editar', 'Editar');
    editar.type = 'button';
    editar.setAttribute('aria-label', 'Editar ' + libro.nombre);
    editar.addEventListener('click', () => abrirFormulario(libro));
    const baja = crear('button', 'boton-baja', 'Dar de baja');
    baja.type = 'button';
    baja.setAttribute('aria-label', 'Dar de baja ' + libro.nombre);
    baja.addEventListener('click', () => abrirDialogoBaja(libro));
    acciones.append(editar, baja);
    const celdaAcciones = crear('td');
    celdaAcciones.append(acciones);
    fila.append(
      crear('td', 'celda-id', String(libro.id)),
      crear('td', 'celda-nombre', libro.nombre),
      crear('td', '', nombreDe(estado.autores, libro.autor_id)),
      crear('td', 'celda-editorial', nombreDe(estado.editoriales, libro.editorial_id)),
      celdaAcciones,
    );
    filas.append(fila);
  }
  if (!libros.length) {
    const [titulo, texto] = pagina > 0
      ? ['No hay más libros en esta página', 'La página anterior era la última. Usa «Anterior» para regresar.']
      : ['Todavía no hay libros', 'Da de alta el primero para que aparezca en el catálogo.'];
    filas.append(filaDeMensaje('fila-mensaje', [crear('h2', '', titulo), crear('p', 'tenue', texto)]));
  }

  $('panel-anterior').disabled = pagina === 0;
  $('panel-siguiente').disabled = libros.length < TAM_PAGINA;
  $('panel-pagina-texto').textContent = textoPagina(pagina, libros.length);
}

function cambiarPaginaPanel(delta) {
  ocultarMensajeOk();
  estado.panel.pagina = Math.max(0, estado.panel.pagina + delta);
  cargarPanel();
}

function mostrarMensajeOk(texto) {
  const caja = $('panel-ok');
  caja.replaceChildren();
  caja.insertAdjacentHTML('afterbegin',
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6L9 17l-5-5"></path></svg>');
  caja.append(texto);
  mostrar(caja, true);
}

function ocultarMensajeOk() { mostrar($('panel-ok'), false); }

const CAMPOS_LIBRO = [
  ['nombre', 'f-nombre', 'err-nombre'],
  ['autor_id', 'f-autor', 'err-autor'],
  ['editorial_id', 'f-editorial', 'err-editorial'],
];

const MENSAJES_LIBRO = {
  nombre: { string_too_short: 'Escribe el nombre del libro.', missing: 'Escribe el nombre del libro.' },
  autor_id: { missing: 'Elige un autor de la lista.' },
  editorial_id: { missing: 'Elige una editorial de la lista.' },
};

function limpiarErroresDelFormulario() {
  mostrar($('form-error'), false);
  for (const [, idCampo, idError] of CAMPOS_LIBRO) limpiarErrorDeCampo(idCampo, idError);
}

function abrirFormulario(libro) {
  ocultarMensajeOk();
  limpiarErroresDelFormulario();
  estado.libroEnEdicion = libro ? libro.id : null;
  $('t-form').textContent = libro ? 'Editar «' + libro.nombre + '»' : 'Dar de alta un libro';
  $('f-nombre').value = libro ? libro.nombre : '';
  $('f-autor').value = libro ? String(libro.autor_id) : '';
  $('f-editorial').value = libro ? String(libro.editorial_id) : '';
  $('contador-nombre').textContent = $('f-nombre').value.length;
  mostrar($('form-libro'), true);
  $('f-nombre').focus();
}

function cerrarFormulario() {
  estado.libroEnEdicion = null;
  limpiarErroresDelFormulario();
  mostrar($('form-libro'), false);
}

async function guardarLibro(evento) {
  evento.preventDefault();
  limpiarErroresDelFormulario();

  // Un select sin elegir no manda el campo: la API contesta 422 "missing" en ese campo.
  const cuerpo = { nombre: $('f-nombre').value };
  if ($('f-autor').value) cuerpo.autor_id = Number($('f-autor').value);
  if ($('f-editorial').value) cuerpo.editorial_id = Number($('f-editorial').value);
  const id = estado.libroEnEdicion;

  $('boton-guardar').disabled = true;
  try {
    const libro = await pedir(id ? '/libros/' + id : '/libros', {
      metodo: id ? 'PUT' : 'POST', json: cuerpo, conToken: true,
    });
    cerrarFormulario();
    mostrarMensajeOk('Se guardó «' + libro.nombre + '».');
    cargarPanel();
  } catch (error) {
    if (error.manejado) return;
    let enCampos = false;
    const otros = [];
    if (error.status === 422 && Array.isArray(error.detail)) {
      for (const e of error.detail) {
        const campo = CAMPOS_LIBRO.find(([nombre]) => nombre === e.loc[e.loc.length - 1]);
        if (campo && e.loc[0] === 'body') {
          errorEnCampo(campo[1], campo[2], mensaje422(e, MENSAJES_LIBRO));
          enCampos = true;
        } else {
          otros.push(e);
        }
      }
    } else if (error.status === 400 && /^No existe un autor/.test(error.detail)) {
      errorEnCampo('f-autor', 'err-autor', error.detail);
      enCampos = true;
    } else if (error.status === 400 && /^No existe un editorial/.test(error.detail)) {
      errorEnCampo('f-editorial', 'err-editorial', error.detail);
      enCampos = true;
    }

    if (enCampos && !otros.length) {
      mostrarAlerta($('form-error'), 'No se guardó.', 'Revisa los campos marcados en rojo.');
    } else if (otros.length) {
      mostrarAlerta($('form-error'), 'No se guardó.', textoDeError({ detail: otros }));
    } else if (error.status === 404) {
      mostrarAlerta($('form-error'), 'No se guardó.', error.detail + '. Puede que lo hayan dado de baja.');
    } else {
      mostrarAlerta($('form-error'), 'No se guardó.', textoDeError(error));
    }
    const primerError = $('form-libro').querySelector('[aria-invalid="true"]');
    if (primerError) primerError.focus();
  } finally {
    $('boton-guardar').disabled = false;
  }
}

// ---------------------------------------------------------------- dar de baja

function abrirDialogoBaja(libro) {
  ocultarMensajeOk();
  estado.libroABorrar = libro;
  $('dlg-nombre').textContent = libro.nombre;
  mostrar($('dlg-confirmar'), true);
  mostrar($('dlg-conflicto'), false);
  mostrar($('dlg-error'), false);
  $('dlg-si').disabled = false;
  $('dialogo-baja').showModal();
  $('dlg-cancelar').focus();
}

function cerrarDialogoBaja() {
  estado.libroABorrar = null;
  $('dialogo-baja').close();
}

async function confirmarBaja() {
  const libro = estado.libroABorrar;
  if (!libro) return;
  $('dlg-si').disabled = true;
  mostrar($('dlg-error'), false);
  try {
    await pedir('/libros/' + libro.id, { metodo: 'DELETE', conToken: true });
    cerrarDialogoBaja();
    mostrarMensajeOk('Se dio de baja «' + libro.nombre + '».');
    cargarPanel();
  } catch (error) {
    if (error.manejado) return;
    if (error.status === 409) {
      $('dlg-conflicto-nombre').textContent = libro.nombre;
      $('dlg-conflicto-detalle').textContent = 'Error 409 · ' + error.detail + ' · el libro no se modificó';
      mostrar($('dlg-confirmar'), false);
      mostrar($('dlg-conflicto'), true);
      $('dlg-entendido').focus();
    } else {
      mostrarAlerta($('dlg-error'), 'No se dio de baja.', textoDeError(error));
      $('dlg-si').disabled = false;
    }
  }
}

// ---------------------------------------------------------------- arranque

function conectarEventos() {
  window.addEventListener('hashchange', mostrarRuta);

  $('filtro-autor').addEventListener('change', (e) => {
    estado.catalogo = { pagina: 0, autorId: e.target.value };
    cargarCatalogo();
  });
  $('boton-quitar-filtro').addEventListener('click', () => {
    estado.catalogo = { pagina: 0, autorId: '' };
    $('filtro-autor').value = '';
    cargarCatalogo();
  });
  $('boton-volver-pagina').addEventListener('click', () => cambiarPaginaCatalogo(-1));
  $('cat-anterior').addEventListener('click', () => cambiarPaginaCatalogo(-1));
  $('cat-siguiente').addEventListener('click', () => cambiarPaginaCatalogo(1));

  $('form-login').addEventListener('submit', enviarLogin);
  $('boton-salir').addEventListener('click', cerrarSesion);

  $('boton-nuevo').addEventListener('click', () => abrirFormulario(null));
  $('boton-cancelar').addEventListener('click', cerrarFormulario);
  $('form-libro').addEventListener('submit', guardarLibro);
  $('f-nombre').addEventListener('input', (e) => { $('contador-nombre').textContent = e.target.value.length; });
  $('panel-anterior').addEventListener('click', () => cambiarPaginaPanel(-1));
  $('panel-siguiente').addEventListener('click', () => cambiarPaginaPanel(1));

  $('dlg-cancelar').addEventListener('click', cerrarDialogoBaja);
  $('dlg-entendido').addEventListener('click', cerrarDialogoBaja);
  $('dlg-si').addEventListener('click', confirmarBaja);
  $('dialogo-baja').addEventListener('close', () => { estado.libroABorrar = null; });
}

conectarEventos();
mostrarRuta();
