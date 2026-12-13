import re


def limpiar_rut(rut: str) -> str:
    return re.sub(r"[^0-9kK]", "", rut).upper()


def validar_rut(rut: str) -> tuple[bool, str]:
    """Valida RUT chileno con Módulo 11. Permite vacío si es opcional."""
    limpio = limpiar_rut(rut)
    if not limpio:
        return True, ""

    if len(limpio) < 7 or len(limpio) > 10:
        return False, "El RUT debe tener entre 7 y 9 dígitos más dígito verificador."

    cuerpo, dv = limpio[:-1], limpio[-1]
    if not cuerpo.isdigit() or not (dv.isdigit() or dv == "K"):
        return False, "Formato de RUT inválido."

    suma = 0
    multiplicador = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1

    resto = 11 - (suma % 11)
    if resto == 11:
        dv_esperado = "0"
    elif resto == 10:
        dv_esperado = "K"
    else:
        dv_esperado = str(resto)

    if dv != dv_esperado:
        return False, "RUT incorrecto (dígito verificador no coincide)."
    return True, "RUT válido"


def formatear_rut(rut: str) -> str:
    limpio = limpiar_rut(rut)
    if len(limpio) < 2:
        return limpio
    cuerpo, dv = limpio[:-1], limpio[-1]
    cuerpo_fmt = f"{int(cuerpo):,}".replace(",", ".")
    return f"{cuerpo_fmt}-{dv}"


def limpiar_telefono(telefono: str) -> str:
    """Extrae solo dígitos y conserva hasta 9 (compatible con registros antiguos con +56)."""
    digitos = re.sub(r"\D", "", telefono or "")
    if len(digitos) > 9:
        return digitos[-9:]
    return digitos


def validar_telefono(telefono: str) -> tuple[bool, str]:
    """Permite vacío o exactamente 9 dígitos numéricos."""
    texto = (telefono or "").strip()
    if not texto:
        return True, ""

    if not texto.isdigit() or len(texto) != 9:
        return False, "El teléfono debe tener exactamente 9 números (ej: 987654321)."
    return True, "Teléfono completo (9 números)"


def formatear_telefono_visual(telefono: str) -> str:
    """Formatea solo para mostrar en pantalla (ej: 9 8765 4321)."""
    digitos = limpiar_telefono(telefono)
    if len(digitos) == 9:
        return f"{digitos[0]} {digitos[1:5]} {digitos[5:]}"
    return digitos


def formatear_pesos(texto_digitos: str) -> str:
    digitos = re.sub(r"\D", "", str(texto_digitos or ""))
    if not digitos:
        return "$0"
    return f"${int(digitos):,}".replace(",", ".")