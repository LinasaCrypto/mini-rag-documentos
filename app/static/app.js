import { $, conEspera, conectarPrompt, crear, enviarJson, leerFormulario, pedir } from "./comun.js";

conectarPrompt(() => pedir("/api/prompt"));

async function cargarLista(elegido = $("ambito").value) {
  const documentos = await pedir("/api/documentos");
  $("lista").replaceChildren(...documentos.map((documento) => {
    const nombre = crear("span", documento.nombre);
    nombre.append(crear("span", documento.paginas === 1 ? "1 página" : `${documento.paginas} páginas`, "suave"));
    const borrar = crear("button", "Borrar", "secundario");
    borrar.type = "button";
    borrar.setAttribute("aria-label", `Borrar ${documento.nombre}`);
    borrar.addEventListener("click", () => conEspera(borrar, "Borrando…", async () => {
      await pedir(`/api/documentos/${documento.id}`, { method: "DELETE" });
      await cargarLista();
    }));
    const fila = crear("li");
    fila.append(nombre, borrar);
    return fila;
  }));
  if (!documentos.length) $("lista").append(crear("li", "Todavía no hay documentos.", "suave"));
  $("ambito").replaceChildren(
    new Option("Todos los documentos", ""), ...documentos.map((d) => new Option(d.nombre, d.id)),
  );
  $("ambito").value = elegido;
  if ($("ambito").selectedIndex < 0) $("ambito").value = "";
}

$("subida").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const datos = leerFormulario(evento.target);
  conEspera($("subir"), "Procesando…", async () => {
    await pedir("/api/documentos", { method: "POST", body: datos });
    evento.target.reset();
    await cargarLista();
    $("pregunta").focus();
  });
});

$("consulta").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const pregunta = $("pregunta").value.trim();
  if (pregunta.length < 3) return;
  const documento_id = $("ambito").value ? Number($("ambito").value) : null;
  conEspera($("preguntar"), "Buscando…", async () => {
    const datos = await enviarJson("/api/preguntas", { pregunta, documento_id });
    const bloque = crear("article", "", "respuesta");
    bloque.append(crear("h3", pregunta), crear("p", datos.respuesta));
    for (const fuente of datos.fuentes) {
      const detalle = crear("details", "", "fuente");
      detalle.append(
        crear("summary", `[${fuente.numero}] ${fuente.documento}, página ${fuente.pagina}`),
        crear("p", fuente.texto),
      );
      bloque.append(detalle);
    }
    $("respuestas").prepend(bloque);
    $("pregunta").value = "";
  });
});

cargarLista().catch((error) => { $("error").textContent = error.message; });
