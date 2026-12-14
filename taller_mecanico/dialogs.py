from PyQt5.QtCore import QDate, QRegularExpression
from PyQt5.QtGui import QRegularExpressionValidator
from PyQt5.QtWidgets import (
    QDateEdit,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from validators import (
    formatear_pesos,
    formatear_rut,
    limpiar_telefono,
    validar_rut,
    validar_telefono,
)


class DialogoCliente(QDialog):
    def __init__(self, parent=None, datos_iniciales: dict | None = None):
        super().__init__(parent)
        self.es_edicion = datos_iniciales is not None
        self.setWindowTitle("Editar Cliente" if self.es_edicion else "Nuevo Cliente")
        self.setMinimumWidth(540)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.input_nombre = QLineEdit()
        self.input_nombre.setPlaceholderText("Ej: Juan Pérez")

        # RUT: solo dígitos, K, punto y guion
        self.input_rut = QLineEdit()
        self.input_rut.setPlaceholderText("Ej: 12345678-9 (sin puntos también sirve)")
        self.input_rut.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[0-9kK.\-]{0,12}$"), self)
        )
        self.input_rut.textChanged.connect(self._actualizar_estado_rut)
        self.input_rut.editingFinished.connect(self._autoformatear_rut)

        self.lbl_estado_rut = QLabel("")
        self.lbl_estado_rut.setObjectName("lblEstado")

        # Teléfono: estrictamente hasta 9 números, sin espacios ni símbolos
        self.input_telefono = QLineEdit()
        self.input_telefono.setPlaceholderText("Solo 9 números, ej: 987654321")
        self.input_telefono.setMaxLength(9)
        self.input_telefono.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[0-9]{0,9}$"), self)
        )
        self.input_telefono.textChanged.connect(self._actualizar_estado_tel)

        self.lbl_estado_tel = QLabel("")
        self.lbl_estado_tel.setObjectName("lblEstado")

        form.addRow("Nombre:", self.input_nombre)
        form.addRow("RUT:", self.input_rut)
        form.addRow("", self.lbl_estado_rut)
        form.addRow("Teléfono (9 dígitos):", self.input_telefono)
        form.addRow("", self.lbl_estado_tel)
        layout.addLayout(form)

        if datos_iniciales:
            self._cargar_iniciales(datos_iniciales)

        layout.addLayout(self._crear_botones_accion())

    def _cargar_iniciales(self, datos: dict) -> None:
        self.input_nombre.setText(datos.get("nombre") or "")
        self.input_rut.setText(datos.get("rut") or "")
        self.input_telefono.setText(limpiar_telefono(datos.get("telefono") or ""))

    def _actualizar_estado_rut(self, texto: str) -> None:
        if not texto.strip():
            self.lbl_estado_rut.setText("")
            return
        es_valido, mensaje = validar_rut(texto)
        color = "#2E7D32" if es_valido else "#C62828"
        icono = "✓" if es_valido else "✗"
        self.lbl_estado_rut.setText(f"{icono} {mensaje}")
        self.lbl_estado_rut.setStyleSheet(f"color: {color}; font-weight: bold;")

    def _actualizar_estado_tel(self, texto: str) -> None:
        largo = len(texto)
        if largo == 0:
            self.lbl_estado_tel.setText("")
            return
        if largo == 9:
            self.lbl_estado_tel.setText("✓ 9 / 9 números")
            self.lbl_estado_tel.setStyleSheet("color: #2E7D32; font-weight: bold;")
        else:
            faltan = 9 - largo
            self.lbl_estado_tel.setText(f"{largo} / 9 números (faltan {faltan})")
            self.lbl_estado_tel.setStyleSheet("color: #E65100; font-weight: bold;")

    def _autoformatear_rut(self) -> None:
        texto = self.input_rut.text().strip()
        if texto:
            es_valido, _ = validar_rut(texto)
            if es_valido:
                self.input_rut.setText(formatear_rut(texto))

    def _crear_botones_accion(self) -> QHBoxLayout:
        fila = QHBoxLayout()
        btn_cancelar = QPushButton("Cancelar")
        btn_guardar = QPushButton("Guardar Cambios" if self.es_edicion else "Guardar Cliente")
        btn_guardar.setObjectName("btnPrimario")
        btn_cancelar.setMinimumHeight(56)
        btn_guardar.setMinimumHeight(56)
        btn_cancelar.clicked.connect(self.reject)
        btn_guardar.clicked.connect(self._validar_y_aceptar)
        fila.addWidget(btn_cancelar)
        fila.addWidget(btn_guardar)
        return fila

    def _validar_y_aceptar(self) -> None:
        if not self.input_nombre.text().strip():
            QMessageBox.warning(self, "Falta información", "Escribe el nombre del cliente.")
            self.input_nombre.setFocus()
            return

        rut_ok, msg_rut = validar_rut(self.input_rut.text())
        if not rut_ok:
            QMessageBox.warning(self, "RUT inválido", msg_rut)
            self.input_rut.setFocus()
            return

        tel_ok, msg_tel = validar_telefono(self.input_telefono.text())
        if not tel_ok:
            QMessageBox.warning(self, "Teléfono inválido", msg_tel)
            self.input_telefono.setFocus()
            return

        self._autoformatear_rut()
        self.accept()

    def obtener_datos(self) -> dict:
        return {
            "nombre": self.input_nombre.text(),
            "rut": self.input_rut.text(),
            "telefono": self.input_telefono.text(),
        }


class DialogoVehiculo(QDialog):
    def __init__(self, nombre_cliente: str, parent=None, datos_iniciales: dict | None = None):
        super().__init__(parent)
        self.es_edicion = datos_iniciales is not None
        self.setWindowTitle("Editar Vehículo" if self.es_edicion else "Agregar Vehículo")
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        lbl = QLabel(f"Cliente: {nombre_cliente}")
        lbl.setObjectName("tituloDialogo")
        layout.addWidget(lbl)

        form = QFormLayout()
        form.setSpacing(12)

        self.input_patente = QLineEdit()
        self.input_patente.setPlaceholderText("Ej: ABCD-12")
        self.input_patente.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z0-9\-]{0,8}$"), self)
        )

        self.input_marca = QLineEdit()
        self.input_marca.setPlaceholderText("Ej: Toyota, Hyundai, Peugeot")

        self.input_modelo = QLineEdit()
        self.input_modelo.setPlaceholderText("Ej: Hilux, Partner, Accent")

        self.input_anio = QLineEdit()
        self.input_anio.setPlaceholderText("Ej: 2019")
        self.input_anio.setMaxLength(4)
        self.input_anio.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[0-9]{0,4}$"), self)
        )

        form.addRow("Patente:", self.input_patente)
        form.addRow("Marca:", self.input_marca)
        form.addRow("Modelo:", self.input_modelo)
        form.addRow("Año:", self.input_anio)
        layout.addLayout(form)

        if datos_iniciales:
            self.input_patente.setText(datos_iniciales.get("patente") or "")
            self.input_marca.setText(datos_iniciales.get("marca") or "")
            self.input_modelo.setText(datos_iniciales.get("modelo") or "")
            self.input_anio.setText(datos_iniciales.get("anio") or "")

        fila = QHBoxLayout()
        btn_cancelar = QPushButton("Cancelar")
        btn_guardar = QPushButton("Guardar Cambios" if self.es_edicion else "Guardar Vehículo")
        btn_guardar.setObjectName("btnPrimario")
        btn_cancelar.setMinimumHeight(56)
        btn_guardar.setMinimumHeight(56)
        btn_cancelar.clicked.connect(self.reject)
        btn_guardar.clicked.connect(self._validar)
        fila.addWidget(btn_cancelar)
        fila.addWidget(btn_guardar)
        layout.addLayout(fila)

    def _validar(self) -> None:
        if not self.input_patente.text().strip() or not self.input_marca.text().strip():
            QMessageBox.warning(self, "Falta información", "Ingresa al menos la patente y la marca.")
            return
        anio = self.input_anio.text().strip()
        if anio and (len(anio) != 4 or not (1950 <= int(anio) <= 2035)):
            QMessageBox.warning(self, "Año inválido", "Ingresa un año válido de 4 dígitos (ej: 2019).")
            self.input_anio.setFocus()
            return
        self.accept()

    def obtener_datos(self) -> dict:
        return {
            "patente": self.input_patente.text(),
            "marca": self.input_marca.text(),
            "modelo": self.input_modelo.text(),
            "anio": self.input_anio.text(),
        }


class DialogoMantencion(QDialog):
    def __init__(self, resumen_vehiculo: str, parent=None, datos_iniciales: dict | None = None):
        super().__init__(parent)
        self.es_edicion = datos_iniciales is not None
        self.setWindowTitle("Editar Mantención" if self.es_edicion else "Nueva Mantención")
        self.setMinimumWidth(600)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        lbl = QLabel(f"Vehículo: {resumen_vehiculo}")
        lbl.setObjectName("tituloDialogo")
        layout.addWidget(lbl)

        # Fecha con botones rápidos Ayer / Hoy
        fila_fecha = QHBoxLayout()
        self.input_fecha = QDateEdit(QDate.currentDate())
        self.input_fecha.setDisplayFormat("dd/MM/yyyy")
        self.input_fecha.setCalendarPopup(True)
        self.input_fecha.setMinimumHeight(48)

        btn_ayer = QPushButton("Ayer")
        btn_hoy = QPushButton("Hoy")
        btn_ayer.setMinimumHeight(48)
        btn_hoy.setMinimumHeight(48)
        btn_ayer.clicked.connect(lambda: self.input_fecha.setDate(QDate.currentDate().addDays(-1)))
        btn_hoy.clicked.connect(lambda: self.input_fecha.setDate(QDate.currentDate()))

        fila_fecha.addWidget(QLabel("Fecha:"))
        fila_fecha.addWidget(self.input_fecha, 2)
        fila_fecha.addWidget(btn_ayer, 1)
        fila_fecha.addWidget(btn_hoy, 1)
        layout.addLayout(fila_fecha)

        # Descripción (obligatoria)
        layout.addWidget(QLabel("Detalle de la mantención (* obligatorio):"))
        self.input_desc = QTextEdit()
        self.input_desc.setPlaceholderText("Detalle del trabajo realizado (obligatorio)...")
        self.input_desc.setMinimumHeight(100)
        layout.addWidget(self.input_desc)

        # Kilometraje (opcional) y Costo (obligatorio)
        form_num = QFormLayout()
        self.input_km = QLineEdit()
        self.input_km.setPlaceholderText("Opcional — solo números, ej: 125000")
        self.input_km.setMaxLength(7)
        self.input_km.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[0-9]{0,7}$"), self)
        )

        self.input_costo = QLineEdit()
        self.input_costo.setPlaceholderText("Obligatorio — solo números, ej: 65000")
        self.input_costo.setMaxLength(9)
        self.input_costo.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[0-9]{0,9}$"), self)
        )
        self.input_costo.textChanged.connect(self._actualizar_vista_costo)

        self.lbl_vista_costo = QLabel("Monto a guardar: $0")
        self.lbl_vista_costo.setStyleSheet("color: #0D47A1; font-weight: bold;")

        form_num.addRow("Kilometraje (opcional):", self.input_km)
        form_num.addRow("Costo ($) *:", self.input_costo)
        form_num.addRow("", self.lbl_vista_costo)
        layout.addLayout(form_num)

        if datos_iniciales:
            self._cargar_iniciales(datos_iniciales)

        fila_btn = QHBoxLayout()
        btn_cancelar = QPushButton("Cancelar")
        btn_guardar = QPushButton("Guardar Cambios" if self.es_edicion else "Guardar Mantención")
        btn_guardar.setObjectName("btnPrimario")
        btn_cancelar.setMinimumHeight(56)
        btn_guardar.setMinimumHeight(56)
        btn_cancelar.clicked.connect(self.reject)
        btn_guardar.clicked.connect(self._validar)
        fila_btn.addWidget(btn_cancelar)
        fila_btn.addWidget(btn_guardar)
        layout.addLayout(fila_btn)

    def _cargar_iniciales(self, datos: dict) -> None:
        fecha_qt = QDate.fromString(datos.get("fecha") or "", "yyyy-MM-dd")
        if fecha_qt.isValid():
            self.input_fecha.setDate(fecha_qt)
        self.input_desc.setPlainText(datos.get("descripcion") or "")
        km = datos.get("kilometraje") or 0
        costo = datos.get("costo") or 0
        self.input_km.setText(str(km) if km else "")
        self.input_costo.setText(str(costo) if costo else "")
        self._actualizar_vista_costo(self.input_costo.text())

    def _actualizar_vista_costo(self, texto: str) -> None:
        self.lbl_vista_costo.setText(f"Monto a guardar: {formatear_pesos(texto)}")

    def _validar(self) -> None:
        if not self.input_desc.toPlainText().strip():
            QMessageBox.warning(
                self, "Falta información", "Debes escribir la descripción del trabajo realizado."
            )
            self.input_desc.setFocus()
            return

        costo_txt = self.input_costo.text().strip()
        if not costo_txt or int(costo_txt) <= 0:
            QMessageBox.warning(
                self, "Falta información", "Debes ingresar el costo de la mantención (mayor a $0)."
            )
            self.input_costo.setFocus()
            return

        self.accept()

    def obtener_datos(self) -> dict:
        return {
            "fecha_iso": self.input_fecha.date().toString("yyyy-MM-dd"),
            "kilometraje": int(self.input_km.text()) if self.input_km.text() else 0,
            "descripcion": self.input_desc.toPlainText().strip(),
            "costo": int(self.input_costo.text()),
        }