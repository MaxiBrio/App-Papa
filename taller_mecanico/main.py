import sys
from datetime import datetime
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScroller,
    QVBoxLayout,
    QWidget,
)

import database as db
from dialogs import DialogoCliente, DialogoMantencion, DialogoVehiculo
from validators import formatear_pesos, formatear_telefono_visual

TAMANO_FUENTE_MIN = 12
TAMANO_FUENTE_MAX = 24
TAMANO_FUENTE_DEFECTO = 16


def generar_estilo_tactil(tamano_base: int) -> str:
    base = max(TAMANO_FUENTE_MIN, min(TAMANO_FUENTE_MAX, tamano_base))
    input_sz = base + 1
    btn_sz = max(12, base - 1)
    titulo_sz = base + 2
    badge_sz = max(11, base - 3)
    estado_sz = max(12, base - 2)
    alto_btn = max(44, base * 3 - 2)

    return f"""
    QWidget {{
        background-color: #F4F6F8;
        color: #1A1A1A;
        font-family: "Segoe UI", Arial;
        font-size: {base}px;
    }}
    QLineEdit, QTextEdit, QDateEdit {{
        background-color: #FFFFFF;
        border: 2px solid #B0BEC5;
        border-radius: 8px;
        padding: 10px;
        font-size: {input_sz}px;
    }}
    QLineEdit:focus, QTextEdit:focus, QDateEdit:focus {{
        border: 2px solid #1565C0;
    }}
    QPushButton {{
        background-color: #FFFFFF;
        border: 2px solid #90A4AE;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: {btn_sz}px;
        font-weight: bold;
        min-height: {alto_btn}px;
    }}
    QPushButton:pressed {{
        background-color: #CFD8DC;
    }}
    QPushButton:disabled {{
        background-color: #ECEFF1;
        color: #90A4AE;
        border-color: #CFD8DC;
    }}
    QPushButton:checked {{
        background-color: #1565C0;
        color: #FFFFFF;
        border-color: #0D47A1;
    }}
    QPushButton#btnPrimario {{
        background-color: #2E7D32;
        color: #FFFFFF;
        border: none;
    }}
    QPushButton#btnPrimario:pressed {{
        background-color: #1B5E20;
    }}
    QPushButton#btnPrimario:disabled {{
        background-color: #A5D6A7;
        color: #FFFFFF;
    }}
    QPushButton#btnEditar {{
        background-color: #FFF8E1;
        color: #E65100;
        border: 2px solid #FB8C00;
    }}
    QPushButton#btnEditar:disabled {{
        background-color: #ECEFF1;
        color: #90A4AE;
        border-color: #CFD8DC;
    }}
    QPushButton#btnRespaldo {{
        background-color: #1565C0;
        color: #FFFFFF;
        border: none;
    }}
    QPushButton#btnPeligro {{
        background-color: #FFFFFF;
        color: #C62828;
        border: 2px solid #C62828;
    }}
    QPushButton#btnPeligro:disabled {{
        background-color: #ECEFF1;
        color: #90A4AE;
        border-color: #CFD8DC;
    }}
    QListWidget {{
        background-color: #FFFFFF;
        border: 2px solid #CFD8DC;
        border-radius: 8px;
        outline: 0;
    }}
    QListWidget::item {{
        border-bottom: 1px solid #E0E0E0;
        padding: 12px 10px;
    }}
    QListWidget::item:selected {{
        background-color: #1565C0;
        color: #FFFFFF;
    }}
    QLabel#tituloSeccion {{
        font-size: {titulo_sz}px;
        font-weight: bold;
        color: #0D47A1;
    }}
    QLabel#tituloDialogo {{
        font-size: {titulo_sz}px;
        font-weight: bold;
    }}
    QLabel#lblEstado {{
        font-size: {estado_sz}px;
        font-weight: bold;
    }}
    QLabel#badgeEdicion {{
        background-color: #FFF3E0;
        color: #BF360C;
        border: 1px solid #FFCC80;
        border-radius: 6px;
        padding: 4px 10px;
        font-size: {badge_sz}px;
        font-weight: bold;
    }}
    QLabel#avisoOk {{
        background-color: #2E7D32;
        color: #FFFFFF;
        font-weight: bold;
        padding: 10px 14px;
        border-radius: 6px;
    }}
    """

def configurar_lista_tactil(lista: QListWidget) -> None:
    lista.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    lista.setWordWrap(True)
    QScroller.grabGesture(lista.viewport(), QScroller.LeftMouseButtonGesture)


def formatear_fecha(fecha_iso: str) -> str:
    try:
        return datetime.strptime(fecha_iso, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return fecha_iso


def formatear_fecha_hora(fecha_hora_iso: str | None) -> str:
    if not fecha_hora_iso:
        return ""
    try:
        return datetime.strptime(fecha_hora_iso, "%Y-%m-%d %H:%M").strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return fecha_hora_iso


class VentanaTaller(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Control de Taller Mecánico")
        self.filtro_tipo = "TODOS"
        self.cliente_actual = None
        self.vehiculo_actual = None
        self.mantencion_actual = None

        try:
            self.tamano_fuente = int(db.obtener_config("tamano_fuente", str(TAMANO_FUENTE_DEFECTO)))
        except ValueError:
            self.tamano_fuente = TAMANO_FUENTE_DEFECTO

        self._construir_interfaz()
        self.aplicar_tamano_fuente(guardar=False)
        self.cargar_clientes()

    def _construir_interfaz(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        raiz = QVBoxLayout(central)
        raiz.setContentsMargins(12, 12, 12, 12)
        raiz.setSpacing(10)

        # Barra superior
        barra_sup = QHBoxLayout()
        self.input_buscar = QLineEdit()
        self.input_buscar.setPlaceholderText("Buscar por nombre, RUT o patente...")
        self.input_buscar.setMinimumHeight(52)
        self.input_buscar.textChanged.connect(lambda: self.cargar_clientes())

        btn_limpiar = QPushButton("Limpiar")
        btn_limpiar.setMinimumHeight(52)
        btn_limpiar.clicked.connect(lambda: self.input_buscar.clear())

        btn_nuevo_cliente = QPushButton("+ Nuevo Cliente")
        btn_nuevo_cliente.setObjectName("btnPrimario")
        btn_nuevo_cliente.setMinimumHeight(52)
        btn_nuevo_cliente.clicked.connect(self.accion_nuevo_cliente)

        btn_respaldo = QPushButton("Guardar Copia (USB)")
        btn_respaldo.setObjectName("btnRespaldo")
        btn_respaldo.setMinimumHeight(52)
        btn_respaldo.clicked.connect(self.accion_respaldar_usb)

        barra_sup.addWidget(self.input_buscar, 4)
        barra_sup.addWidget(btn_limpiar, 1)
        barra_sup.addWidget(btn_nuevo_cliente, 2)
        barra_sup.addWidget(btn_respaldo, 2)
        self.btn_fuente_menos = QPushButton("A-")
        self.btn_fuente_menos.setToolTip("Achicar letra")
        self.btn_fuente_menos.setMinimumHeight(52)
        self.btn_fuente_menos.setMinimumWidth(62)
        self.btn_fuente_menos.clicked.connect(lambda: self.cambiar_tamano_fuente(-2))

        self.btn_fuente_mas = QPushButton("A+")
        self.btn_fuente_mas.setToolTip("Agrandar letra")
        self.btn_fuente_mas.setMinimumHeight(52)
        self.btn_fuente_mas.setMinimumWidth(62)
        self.btn_fuente_mas.clicked.connect(lambda: self.cambiar_tamano_fuente(2))

        barra_sup.addWidget(self.btn_fuente_menos)
        barra_sup.addWidget(self.btn_fuente_mas)
        raiz.addLayout(barra_sup)

        # Cuerpo principal: 2 columnas
        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(14)

        # --- COLUMNA IZQUIERDA (38%): CLIENTES ---
        col_izq = QVBoxLayout()
        col_izq.setSpacing(8)

        cab_cli = QHBoxLayout()
        lbl_clientes = QLabel("1. Clientes")
        lbl_clientes.setObjectName("tituloSeccion")
        self.lbl_edit_cliente = QLabel("")
        self.lbl_edit_cliente.setObjectName("badgeEdicion")
        self.lbl_edit_cliente.setVisible(False)
        cab_cli.addWidget(lbl_clientes)
        cab_cli.addStretch()
        cab_cli.addWidget(self.lbl_edit_cliente)
        col_izq.addLayout(cab_cli)

        fila_filtros = QHBoxLayout()
        self.btn_todos = QPushButton("Todos")
        self.btn_personas = QPushButton("Personas")
        self.btn_empresas = QPushButton("Empresas")
        for btn, valor in (
            (self.btn_todos, "TODOS"),
            (self.btn_personas, "PERSONA"),
            (self.btn_empresas, "EMPRESA"),
        ):
            btn.setCheckable(True)
            btn.clicked.connect(lambda _, v=valor: self.cambiar_filtro(v))
            fila_filtros.addWidget(btn)
        self.btn_todos.setChecked(True)
        col_izq.addLayout(fila_filtros)

        fila_acc_cli = QHBoxLayout()
        fila_acc_cli.setSpacing(10)
        self.btn_editar_cliente = QPushButton("Editar Cliente")
        self.btn_editar_cliente.setObjectName("btnEditar")
        self.btn_editar_cliente.setEnabled(False)
        self.btn_editar_cliente.clicked.connect(self.accion_editar_cliente)

        self.btn_borrar_cliente = QPushButton("Borrar")
        self.btn_borrar_cliente.setObjectName("btnPeligro")
        self.btn_borrar_cliente.setEnabled(False)
        self.btn_borrar_cliente.clicked.connect(self.accion_borrar_cliente)

        fila_acc_cli.addWidget(self.btn_editar_cliente, 2)
        fila_acc_cli.addWidget(self.btn_borrar_cliente, 1)
        col_izq.addLayout(fila_acc_cli)

        self.lista_clientes = QListWidget()
        configurar_lista_tactil(self.lista_clientes)
        self.lista_clientes.currentItemChanged.connect(self.al_seleccionar_cliente)
        col_izq.addWidget(self.lista_clientes)
        cuerpo.addLayout(col_izq, 38)

        # --- COLUMNA DERECHA (62%): VEHÍCULOS + MANTENCIONES ---
        col_der = QVBoxLayout()
        col_der.setSpacing(8)

        # Panel Vehículos
        cab_veh = QHBoxLayout()
        self.lbl_vehiculos = QLabel("2. Vehículos del cliente")
        self.lbl_vehiculos.setObjectName("tituloSeccion")
        self.lbl_edit_vehiculo = QLabel("")
        self.lbl_edit_vehiculo.setObjectName("badgeEdicion")
        self.lbl_edit_vehiculo.setVisible(False)
        cab_veh.addWidget(self.lbl_vehiculos)
        cab_veh.addStretch()
        cab_veh.addWidget(self.lbl_edit_vehiculo)
        col_der.addLayout(cab_veh)

        fila_acc_veh = QHBoxLayout()
        fila_acc_veh.setSpacing(10)
        self.btn_nuevo_vehiculo = QPushButton("+ Agregar Vehículo")
        self.btn_nuevo_vehiculo.setObjectName("btnPrimario")
        self.btn_nuevo_vehiculo.setEnabled(False)
        self.btn_nuevo_vehiculo.clicked.connect(self.accion_nuevo_vehiculo)

        self.btn_editar_vehiculo = QPushButton("Editar Auto")
        self.btn_editar_vehiculo.setObjectName("btnEditar")
        self.btn_editar_vehiculo.setEnabled(False)
        self.btn_editar_vehiculo.clicked.connect(self.accion_editar_vehiculo)

        self.btn_borrar_vehiculo = QPushButton("Borrar")
        self.btn_borrar_vehiculo.setObjectName("btnPeligro")
        self.btn_borrar_vehiculo.setEnabled(False)
        self.btn_borrar_vehiculo.clicked.connect(self.accion_borrar_vehiculo)

        fila_acc_veh.addWidget(self.btn_nuevo_vehiculo, 2)
        fila_acc_veh.addWidget(self.btn_editar_vehiculo, 2)
        fila_acc_veh.addWidget(self.btn_borrar_vehiculo, 1)
        col_der.addLayout(fila_acc_veh)

        self.lista_vehiculos = QListWidget()
        configurar_lista_tactil(self.lista_vehiculos)
        self.lista_vehiculos.currentItemChanged.connect(self.al_seleccionar_vehiculo)
        col_der.addWidget(self.lista_vehiculos, 4)

        # Panel Mantenciones
        cab_mant = QHBoxLayout()
        self.lbl_mantenciones = QLabel("3. Historial de mantenciones")
        self.lbl_mantenciones.setObjectName("tituloSeccion")
        self.lbl_edit_mantencion = QLabel("")
        self.lbl_edit_mantencion.setObjectName("badgeEdicion")
        self.lbl_edit_mantencion.setVisible(False)
        cab_mant.addWidget(self.lbl_mantenciones)
        cab_mant.addStretch()
        cab_mant.addWidget(self.lbl_edit_mantencion)
        col_der.addLayout(cab_mant)

        fila_acc_mant = QHBoxLayout()
        fila_acc_mant.setSpacing(10)
        self.btn_nueva_mantencion = QPushButton("+ Nueva Mantención")
        self.btn_nueva_mantencion.setObjectName("btnPrimario")
        self.btn_nueva_mantencion.setEnabled(False)
        self.btn_nueva_mantencion.clicked.connect(self.accion_nueva_mantencion)

        self.btn_editar_mantencion = QPushButton("Editar Mantención")
        self.btn_editar_mantencion.setObjectName("btnEditar")
        self.btn_editar_mantencion.setEnabled(False)
        self.btn_editar_mantencion.clicked.connect(self.accion_editar_mantencion)

        self.btn_borrar_mantencion = QPushButton("Borrar")
        self.btn_borrar_mantencion.setObjectName("btnPeligro")
        self.btn_borrar_mantencion.setEnabled(False)
        self.btn_borrar_mantencion.clicked.connect(self.accion_borrar_mantencion)

        fila_acc_mant.addWidget(self.btn_nueva_mantencion, 2)
        fila_acc_mant.addWidget(self.btn_editar_mantencion, 2)
        fila_acc_mant.addWidget(self.btn_borrar_mantencion, 1)
        col_der.addLayout(fila_acc_mant)

        self.lista_mantenciones = QListWidget()
        configurar_lista_tactil(self.lista_mantenciones)
        self.lista_mantenciones.currentItemChanged.connect(self.al_seleccionar_mantencion)
        col_der.addWidget(self.lista_mantenciones, 6)

        cuerpo.addLayout(col_der, 62)
        raiz.addLayout(cuerpo)

        # Banner de confirmación abajo
        self.lbl_aviso = QLabel("")
        self.lbl_aviso.setObjectName("avisoOk")
        self.lbl_aviso.setVisible(False)
        raiz.addWidget(self.lbl_aviso)

    def _actualizar_badge_edicion(self, etiqueta: QLabel, fecha_hora_iso: str | None) -> None:
        if fecha_hora_iso:
            etiqueta.setText(f"Editado: {formatear_fecha_hora(fecha_hora_iso)}")
            etiqueta.setVisible(True)
        else:
            etiqueta.setVisible(False)

    def _confirmar_borrado(self, mensaje: str) -> bool:
        caja = QMessageBox(self)
        caja.setWindowTitle("Confirmar borrado")
        caja.setText(mensaje)
        btn_no = caja.addButton("Cancelar", QMessageBox.RejectRole)
        btn_si = caja.addButton("Sí, borrar", QMessageBox.AcceptRole)
        caja.setDefaultButton(btn_no)
        caja.exec_()
        return caja.clickedButton() == btn_si

    def mostrar_aviso(self, mensaje: str) -> None:
        self.lbl_aviso.setText(f"✓ {mensaje}")
        self.lbl_aviso.setVisible(True)
        QTimer.singleShot(3500, lambda: self.lbl_aviso.setVisible(False))

    def cambiar_filtro(self, valor: str) -> None:
        self.filtro_tipo = valor
        self.btn_todos.setChecked(valor == "TODOS")
        self.btn_personas.setChecked(valor == "PERSONA")
        self.btn_empresas.setChecked(valor == "EMPRESA")
        self.cargar_clientes()

    # --- CARGA DE LISTAS ---

    def cargar_clientes(self, seleccionar_id: int | None = None) -> None:
        self.lista_clientes.clear()
        self.lista_vehiculos.clear()
        self.lista_mantenciones.clear()
        self.cliente_actual = None
        self.vehiculo_actual = None
        self.mantencion_actual = None

        self.btn_editar_cliente.setEnabled(False)
        self.btn_borrar_cliente.setEnabled(False)
        self.btn_nuevo_vehiculo.setEnabled(False)
        self.btn_editar_vehiculo.setEnabled(False)
        self.btn_borrar_vehiculo.setEnabled(False)
        self.btn_nueva_mantencion.setEnabled(False)
        self.btn_editar_mantencion.setEnabled(False)
        self.btn_borrar_mantencion.setEnabled(False)

        self.lbl_edit_cliente.setVisible(False)
        self.lbl_edit_vehiculo.setVisible(False)
        self.lbl_edit_mantencion.setVisible(False)
        self.lbl_vehiculos.setText("2. Vehículos del cliente")
        self.lbl_mantenciones.setText("3. Historial de mantenciones")

        clientes = db.listar_clientes(self.filtro_tipo, self.input_buscar.text())
        item_objetivo = None
        for c in clientes:
            etiqueta = "EMPRESA" if c["tipo"] == "EMPRESA" else "PERSONA"
            cant = c["total_vehiculos"]
            unidad = "vehículo" if cant == 1 else "vehículos"
            tel = f" | Tel: {formatear_telefono_visual(c['telefono'])}" if c["telefono"] else ""
            editado = f"\nEditado: {formatear_fecha_hora(c['editado_en'])}" if c["editado_en"] else ""
            texto = f"{c['nombre']}\n[{etiqueta}]  {cant} {unidad}{tel}{editado}"
            item = QListWidgetItem(texto)
            item.setData(Qt.UserRole, dict(c))
            self.lista_clientes.addItem(item)
            if seleccionar_id and c["id"] == seleccionar_id:
                item_objetivo = item

        if item_objetivo:
            self.lista_clientes.setCurrentItem(item_objetivo)

    def al_seleccionar_cliente(self, actual: QListWidgetItem, _anterior) -> None:
        self.lista_vehiculos.clear()
        self.lista_mantenciones.clear()
        self.vehiculo_actual = None
        self.mantencion_actual = None

        self.btn_editar_vehiculo.setEnabled(False)
        self.btn_borrar_vehiculo.setEnabled(False)
        self.btn_nueva_mantencion.setEnabled(False)
        self.btn_editar_mantencion.setEnabled(False)
        self.btn_borrar_mantencion.setEnabled(False)
        self.lbl_edit_vehiculo.setVisible(False)
        self.lbl_edit_mantencion.setVisible(False)
        self.lbl_mantenciones.setText("3. Historial de mantenciones")

        if not actual:
            self.cliente_actual = None
            self.btn_editar_cliente.setEnabled(False)
            self.btn_borrar_cliente.setEnabled(False)
            self.btn_nuevo_vehiculo.setEnabled(False)
            self.lbl_edit_cliente.setVisible(False)
            return

        self.cliente_actual = actual.data(Qt.UserRole)
        self.btn_editar_cliente.setEnabled(True)
        self.btn_borrar_cliente.setEnabled(True)
        self.btn_nuevo_vehiculo.setEnabled(True)
        self._actualizar_badge_edicion(self.lbl_edit_cliente, self.cliente_actual.get("editado_en"))

        contacto = (
            f" (Enc.: {self.cliente_actual['contacto_flota']})"
            if self.cliente_actual["contacto_flota"]
            else ""
        )
        self.lbl_vehiculos.setText(f"2. Vehículos de {self.cliente_actual['nombre']}{contacto}")
        self.cargar_vehiculos()

    def cargar_vehiculos(self, seleccionar_id: int | None = None) -> None:
        self.lista_vehiculos.clear()
        self.lista_mantenciones.clear()
        self.vehiculo_actual = None
        self.mantencion_actual = None
        if not self.cliente_actual:
            return

        vehiculos = db.listar_vehiculos(self.cliente_actual["id"])
        item_objetivo = None
        for v in vehiculos:
            anio = f" ({v['anio']})" if v["anio"] else ""
            editado = f"  |  Editado: {formatear_fecha_hora(v['editado_en'])}" if v["editado_en"] else ""
            texto = f"{v['patente']}  —  {v['marca']} {v['modelo']}{anio}{editado}"
            item = QListWidgetItem(texto)
            item.setData(Qt.UserRole, dict(v))
            self.lista_vehiculos.addItem(item)
            if seleccionar_id and v["id"] == seleccionar_id:
                item_objetivo = item

        if item_objetivo:
            self.lista_vehiculos.setCurrentItem(item_objetivo)
        elif self.lista_vehiculos.count() == 1:
            self.lista_vehiculos.setCurrentRow(0)

    def al_seleccionar_vehiculo(self, actual: QListWidgetItem, _anterior) -> None:
        self.lista_mantenciones.clear()
        self.mantencion_actual = None
        self.btn_editar_mantencion.setEnabled(False)
        self.btn_borrar_mantencion.setEnabled(False)
        self.lbl_edit_mantencion.setVisible(False)

        if not actual:
            self.vehiculo_actual = None
            self.btn_editar_vehiculo.setEnabled(False)
            self.btn_borrar_vehiculo.setEnabled(False)
            self.btn_nueva_mantencion.setEnabled(False)
            self.lbl_edit_vehiculo.setVisible(False)
            return

        self.vehiculo_actual = actual.data(Qt.UserRole)
        self.btn_editar_vehiculo.setEnabled(True)
        self.btn_borrar_vehiculo.setEnabled(True)
        self.btn_nueva_mantencion.setEnabled(True)
        self._actualizar_badge_edicion(self.lbl_edit_vehiculo, self.vehiculo_actual.get("editado_en"))

        self.lbl_mantenciones.setText(
            f"3. Mantenciones de {self.vehiculo_actual['patente']} "
            f"({self.vehiculo_actual['marca']} {self.vehiculo_actual['modelo']})"
        )
        self.cargar_mantenciones()

    def cargar_mantenciones(self, seleccionar_id: int | None = None) -> None:
        self.lista_mantenciones.clear()
        self.mantencion_actual = None
        self.btn_editar_mantencion.setEnabled(False)
        self.btn_borrar_mantencion.setEnabled(False)
        self.lbl_edit_mantencion.setVisible(False)
        if not self.vehiculo_actual:
            return

        item_objetivo = None
        for m in db.listar_mantenciones(self.vehiculo_actual["id"]):
            fecha = formatear_fecha(m["fecha"])
            km = f"{m['kilometraje']:,} km".replace(",", ".") if m["kilometraje"] else "Sin km"
            costo = formatear_pesos(m["costo"]) if m["costo"] else "Sin costo"
            editado = f"  |  Editado: {formatear_fecha_hora(m['editado_en'])}" if m["editado_en"] else ""
            texto = f"{fecha}  |  {km}  |  {costo}{editado}\n{m['descripcion']}"
            item = QListWidgetItem(texto)
            item.setData(Qt.UserRole, dict(m))
            self.lista_mantenciones.addItem(item)
            if seleccionar_id and m["id"] == seleccionar_id:
                item_objetivo = item

        if item_objetivo:
            self.lista_mantenciones.setCurrentItem(item_objetivo)

    def al_seleccionar_mantencion(self, actual: QListWidgetItem, _anterior) -> None:
        if not actual:
            self.mantencion_actual = None
            self.btn_editar_mantencion.setEnabled(False)
            self.btn_borrar_mantencion.setEnabled(False)
            self.lbl_edit_mantencion.setVisible(False)
            return

        self.mantencion_actual = actual.data(Qt.UserRole)
        self.btn_editar_mantencion.setEnabled(True)
        self.btn_borrar_mantencion.setEnabled(True)
        self._actualizar_badge_edicion(self.lbl_edit_mantencion, self.mantencion_actual.get("editado_en"))

    # --- ACCIONES CLIENTES ---

    def accion_nuevo_cliente(self) -> None:
        dlg = DialogoCliente(self)
        if dlg.exec_() == dlg.Accepted:
            nuevo_id = db.crear_cliente(**dlg.obtener_datos())
            self.cargar_clientes(seleccionar_id=nuevo_id)
            self.mostrar_aviso("Cliente guardado correctamente.")

    def accion_editar_cliente(self) -> None:
        if not self.cliente_actual:
            return
        cliente_id = self.cliente_actual["id"]
        vehiculo_id = self.vehiculo_actual["id"] if self.vehiculo_actual else None
        dlg = DialogoCliente(self, datos_iniciales=self.cliente_actual)
        if dlg.exec_() == dlg.Accepted:
            db.actualizar_cliente(cliente_id, **dlg.obtener_datos())
            self.cargar_clientes(seleccionar_id=cliente_id)
            if vehiculo_id:
                self.cargar_vehiculos(seleccionar_id=vehiculo_id)
            self.mostrar_aviso("Cliente actualizado.")

    def accion_borrar_cliente(self) -> None:
        if not self.cliente_actual:
            return
        cant = self.cliente_actual["total_vehiculos"]
        aviso_extra = f"\n(Tiene {cant} vehículo(s) asociado(s))" if cant else ""
        if self._confirmar_borrado(f"¿Desea borrar al cliente '{self.cliente_actual['nombre']}'?{aviso_extra}"):
            db.desactivar_cliente(self.cliente_actual["id"])
            self.cargar_clientes()
            self.mostrar_aviso("Cliente borrado de la lista.")

    # --- ACCIONES VEHÍCULOS ---

    def accion_nuevo_vehiculo(self) -> None:
        if not self.cliente_actual:
            return
        cliente_id = self.cliente_actual["id"]
        dlg = DialogoVehiculo(self.cliente_actual["nombre"], self)
        if dlg.exec_() == dlg.Accepted:
            nuevo_id = db.crear_vehiculo(cliente_id, **dlg.obtener_datos())
            self.cargar_clientes(seleccionar_id=cliente_id)
            self.cargar_vehiculos(seleccionar_id=nuevo_id)
            self.mostrar_aviso("Vehículo agregado.")

    def accion_editar_vehiculo(self) -> None:
        if not self.cliente_actual or not self.vehiculo_actual:
            return
        vehiculo_id = self.vehiculo_actual["id"]
        dlg = DialogoVehiculo(self.cliente_actual["nombre"], self, datos_iniciales=self.vehiculo_actual)
        if dlg.exec_() == dlg.Accepted:
            db.actualizar_vehiculo(vehiculo_id, **dlg.obtener_datos())
            self.cargar_vehiculos(seleccionar_id=vehiculo_id)
            self.mostrar_aviso("Vehículo actualizado.")

    def accion_borrar_vehiculo(self) -> None:
        if not self.cliente_actual or not self.vehiculo_actual:
            return
        cliente_id = self.cliente_actual["id"]
        cant = self.vehiculo_actual.get("total_mantenciones", 0)
        aviso_extra = f"\n(Tiene {cant} mantención(es) registrada(s))" if cant else ""
        msg = f"¿Desea borrar el vehículo {self.vehiculo_actual['patente']} ({self.vehiculo_actual['marca']})?{aviso_extra}"
        if self._confirmar_borrado(msg):
            db.desactivar_vehiculo(self.vehiculo_actual["id"])
            self.cargar_clientes(seleccionar_id=cliente_id)
            self.mostrar_aviso("Vehículo borrado.")

    # --- ACCIONES MANTENCIONES ---

    def accion_nueva_mantencion(self) -> None:
        if not self.vehiculo_actual:
            return
        resumen = f"{self.vehiculo_actual['patente']} - {self.vehiculo_actual['marca']} {self.vehiculo_actual['modelo']}"
        dlg = DialogoMantencion(resumen, self)
        if dlg.exec_() == dlg.Accepted:
            nuevo_id = db.crear_mantencion(self.vehiculo_actual["id"], **dlg.obtener_datos())
            self.cargar_mantenciones(seleccionar_id=nuevo_id)
            self.mostrar_aviso("Mantención registrada.")

    def accion_editar_mantencion(self) -> None:
        if not self.vehiculo_actual or not self.mantencion_actual:
            return
        mantencion_id = self.mantencion_actual["id"]
        resumen = f"{self.vehiculo_actual['patente']} - {self.vehiculo_actual['marca']} {self.vehiculo_actual['modelo']}"
        dlg = DialogoMantencion(resumen, self, datos_iniciales=self.mantencion_actual)
        if dlg.exec_() == dlg.Accepted:
            db.actualizar_mantencion(mantencion_id, **dlg.obtener_datos())
            self.cargar_mantenciones(seleccionar_id=mantencion_id)
            self.mostrar_aviso("Mantención actualizada.")

    def accion_borrar_mantencion(self) -> None:
        if not self.mantencion_actual:
            return
        fecha = formatear_fecha(self.mantencion_actual["fecha"])
        if self._confirmar_borrado(f"¿Desea borrar la mantención del {fecha}?"):
            db.desactivar_mantencion(self.mantencion_actual["id"])
            self.cargar_mantenciones()
            self.mostrar_aviso("Mantención borrada del historial.")

    def cambiar_tamano_fuente(self, delta: int) -> None:
        nuevo = max(TAMANO_FUENTE_MIN, min(TAMANO_FUENTE_MAX, self.tamano_fuente + delta))
        if nuevo == self.tamano_fuente:
            return
        self.tamano_fuente = nuevo
        self.aplicar_tamano_fuente(guardar=True)
        self.mostrar_aviso(f"Tamaño de letra ajustado a {self.tamano_fuente} px.")

    def aplicar_tamano_fuente(self, guardar: bool = True) -> None:
        app = QApplication.instance()
        if app:
            app.setStyleSheet(generar_estilo_tactil(self.tamano_fuente))

        self.btn_fuente_menos.setEnabled(self.tamano_fuente > TAMANO_FUENTE_MIN)
        self.btn_fuente_mas.setEnabled(self.tamano_fuente < TAMANO_FUENTE_MAX)

        # Recalcula alto de filas en PyQt5 para evitar texto cortado al agrandar
        self.lista_clientes.doItemsLayout()
        self.lista_vehiculos.doItemsLayout()
        self.lista_mantenciones.doItemsLayout()

        if guardar:
            db.guardar_config("tamano_fuente", str(self.tamano_fuente))

    # --- RESPALDO Y CIERRE ---

    def accion_respaldar_usb(self) -> None:
        carpeta = QFileDialog.getExistingDirectory(
            self, "Seleccione el Pendrive o carpeta para guardar la copia"
        )
        if carpeta:
            archivo = db.respaldar_en_carpeta(carpeta)
            self.mostrar_aviso(f"Copia guardada en: {archivo.name}")

    def closeEvent(self, event) -> None:
        db.respaldo_automatico()
        super().closeEvent(event)


if __name__ == "__main__":
    db.inicializar_db()
    app = QApplication(sys.argv)
    ventana = VentanaTaller()
    ventana.showMaximized()
    sys.exit(app.exec_())