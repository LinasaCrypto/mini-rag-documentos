"""Prompts organizados con un marco conocido: RTF, CO-STAR o CRISPE."""

from dataclasses import dataclass

MARCOS = {
    "RTF": ("Rol", "Tarea", "Formato"),
    "CO-STAR": ("Contexto", "Objetivo", "Estilo", "Tono", "Audiencia", "Respuesta"),
    "CRISPE": (
        "Capacidad y rol",
        "Insight (contexto)",
        "Statement (tarea)",
        "Personalidad",
        "Experimentación",
    ),
}


@dataclass(frozen=True)
class Prompt:
    marco: str
    secciones: dict[str, str]

    def __post_init__(self) -> None:
        # Avisa enseguida si falta una parte del marco o sobra otra.
        if tuple(self.secciones) != MARCOS[self.marco]:
            raise ValueError(f"Las secciones no corresponden al marco {self.marco}.")

    def texto(self) -> str:
        """Texto que recibe la IA, con un título por cada parte del marco."""
        return "\n\n".join(f"# {titulo}\n{texto}" for titulo, texto in self.secciones.items())

    def como_json(self) -> dict:
        """Forma en que la página muestra el prompt."""
        return {
            "marco": self.marco,
            "secciones": [{"titulo": t, "texto": x} for t, x in self.secciones.items()],
        }
