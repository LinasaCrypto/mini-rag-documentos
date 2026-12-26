// Funciones que comparten todas las páginas del proyecto.
export const $ = (id) => document.getElementById(id);

export async function pedir(ruta, opciones) {
  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new Error("No hay conexión con el servidor.");
  }
  if (respuesta.status === 204) return null;
  const datos = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) {
    throw new Error(typeof datos.detail === "string" ? datos.detail : "Revisa los datos enviados.");
  }
  return datos;
}

export const enviarJson = (ruta, datos) => pedir(ruta, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(datos),
});

// textContent evita que el texto del usuario o de la IA se ejecute como HTML.
export function crear(etiqueta, texto = "", clase = "") {
  const elemento = document.createElement(etiqueta);
  elemento.textContent = texto;
  elemento.className = clase;
  return elemento;
}

// Datos de un formulario, sin los archivos que quedaron vacíos.
export function leerFormulario(formulario) {
  const datos = new FormData(formulario);
  for (const [clave, valor] of [...datos]) {
    if (valor instanceof File && !valor.name) datos.delete(clave);
  }
  return datos;
}

// Ejecuta una tarea con el botón bloqueado y muestra el error si falla.
export async function conEspera(boton, textoEspera, tarea) {
  const original = boton.textContent;
  boton.disabled = true;
  boton.textContent = textoEspera;
  $("error").textContent = "";
  try {
    await tarea();
  } catch (error) {
    $("error").textContent = error.message;
  } finally {
    boton.disabled = false;
    boton.textContent = original;
  }
}

export async function copiar(boton, texto) {
  const original = boton.dataset.texto ??= boton.textContent;
  try {
    await navigator.clipboard.writeText(texto);
    boton.textContent = "Copiado";
  } catch {
    boton.textContent = "No se pudo copiar";
  }
  setTimeout(() => { boton.textContent = original; }, 1500);
}

export function descargar(nombre, texto, tipo) {
  const enlace = document.createElement("a");
  enlace.href = URL.createObjectURL(new Blob([texto], { type: tipo }));
  enlace.download = nombre;
  enlace.click();
  setTimeout(() => URL.revokeObjectURL(enlace.href), 1000);
}

// Muestra el prompt que se enviará, con las opciones elegidas en ese momento.
export function conectarPrompt(obtener) {
  const caja = $("prompt");
  let pedido = 0;
  const actualizar = async () => {
    if (!caja.open) return;
    const numero = ++pedido;
    const contenido = caja.querySelector("div");
    try {
      const prompt = await obtener();
      if (numero !== pedido) return;
      contenido.replaceChildren(crear("p", `Marco: ${prompt.marco}`, "suave"));
      for (const { titulo, texto } of prompt.secciones) {
        contenido.append(crear("h3", titulo), crear("p", texto));
      }
    } catch (error) {
      if (numero === pedido) contenido.replaceChildren(crear("p", error.message, "error"));
    }
  };
  caja.addEventListener("toggle", actualizar);
  return actualizar;
}

pedir("/api/estado")
  .then((estado) => { $("aviso").hidden = !estado.demo; })
  .catch((error) => { $("error").textContent = error.message; });
