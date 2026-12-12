import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Basic as Basic
import QtQuick.Dialogs
import QtQuick.Layouts
import "desplazamiento.js" as Desplazamiento
import "duracion.js" as Duracion

Page {
    id: pagina
    background: Rectangle { color: Tema.noche }

    // Texto con el que se filtró la grilla por última vez (el campo puede ir adelantado por la espera)
    property string filtro: ""
    // Vale "todas", "vistas" o "noVistas" y vive en el modelo para que buscar o elegir época o duración lo restablezca
    readonly property string vistas: puente.catalogo.vistas
    // La recomendación (botón y franja) solo se ofrece con el catálogo sin buscar ni filtrar
    readonly property bool sinFiltros: filtro === "" && puente.catalogo.vistas !== "vistas"
                                       && puente.catalogo.periodo === "" && puente.catalogo.duracion === ""
                                       && puente.catalogo.pais === ""
                                       && !puente.catalogo.soloIncompletas

    function filtrarVistas(cuales) { puente.catalogo.filtrarVistas(cuales) }

    // Opción del filtro de vistas: rótulo que se subraya en crema cuando está elegida
    component OpcionVistas: AbstractButton {
        id: opcion
        required property string valor
        readonly property bool elegida: pagina.vistas === valor
        implicitHeight: Tema.px(38)
        leftPadding: Tema.px(10)
        rightPadding: Tema.px(10)
        focusPolicy: Qt.TabFocus
        hoverEnabled: true
        onClicked: pagina.filtrarVistas(valor)
        Keys.onReturnPressed: clicked()
        Keys.onEnterPressed: clicked()
        contentItem: Text {
            text: opcion.text
            verticalAlignment: Text.AlignVCenter
            font.family: Tema.rotulo
            font.pixelSize: Tema.px(15)
            font.weight: Font.DemiBold
            font.letterSpacing: 0.2
            color: opcion.elegida || opcion.hovered ? Tema.crema : Tema.tenue
        }
        background: Item {
            Rectangle {
                visible: opcion.visualFocus
                anchors.fill: parent
                anchors.margins: -Tema.px(4)
                radius: Tema.px(6)
                color: "transparent"
                border.width: Tema.px(3)
                border.color: Tema.tubo
            }
            Rectangle {
                visible: opcion.elegida
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.leftMargin: opcion.leftPadding
                anchors.rightMargin: opcion.rightPadding
                height: Tema.px(2)
                color: Tema.crema
            }
        }
    }

    function abrir(id) { pagina.StackView.view.push("Detalle.qml", { peliculaId: id }) }

    function filtrar(texto) {
        espera.stop()
        filtro = texto.trim()
        puente.catalogo.filtrar(filtro)
    }

    // La bandera del detalle trae acá y la búsqueda se limpia para que no esconda las de ese país
    function filtrarPorPais(pais) {
        limpiarBusqueda()
        puente.catalogo.filtrarPais(pais)
    }

    function limpiarBusqueda() {
        buscador.text = ""
        filtrar("")
        grilla.forceActiveFocus()
    }

    // Filtra unos 300 ms después de la última tecla, para no rearmar la grilla con cada letra
    Timer { id: espera; interval: 300; onTriggered: pagina.filtrar(buscador.text) }

    Shortcut {
        sequences: [StandardKey.Find, "/"]
        enabled: pagina.StackView.status === StackView.Active && !buscador.activeFocus
        onActivated: { buscador.forceActiveFocus(); buscador.selectAll() }
    }

    property bool escanearAlEntrar: false
    function avisar(texto) {
        sumadas.text = texto
        sumadas.visible = true
        ocultarSumadas.restart()
    }

    Component.onCompleted: {
        grilla.forceActiveFocus()
        const avisos = puente.avisosIniciales()
        if (avisos.length > 0) avisar(avisos.join(" "))
        if (escanearAlEntrar) dialogo.iniciar()
        puente.buscarActualizacionAlAbrir()
    }
    StackView.onActivated: grilla.forceActiveFocus()

    header: Rectangle {
        implicitHeight: Tema.px(68)
        color: Tema.noche
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Tema.linea }

        // Todos los controles miden 38; los Boton van con enBarra para dibujarse a la misma altura que el selector de época
        RowLayout {
            id: barra
            anchors.fill: parent
            // ← y → pasan al control vecino de la barra, sin salir de ella; el buscador las usa para el cursor
            Keys.onLeftPressed: moverFoco(false)
            Keys.onRightPressed: moverFoco(true)
            function moverFoco(adelante) {
                const actual = pagina.Window.activeFocusItem
                const vecino = actual.nextItemInFocusChain(adelante)
                let ancestro = vecino
                while (ancestro && ancestro !== barra) ancestro = ancestro.parent
                // La cadena de foco da la vuelta; en los extremos la barra no se mueve
                const avanza = vecino.mapToItem(barra, 0, 0).x > actual.mapToItem(barra, 0, 0).x
                if (ancestro && avanza === adelante) vecino.forceActiveFocus(Qt.TabFocusReason)
            }
            anchors.leftMargin: Tema.px(40)
            anchors.rightMargin: Tema.px(40)
            spacing: Tema.px(20)

            Basic.TextField {
                id: buscador
                // Cede ancho para que un aviso no empuje los botones fuera de la ventana
                Layout.fillWidth: true
                Layout.minimumWidth: Tema.px(200)
                Layout.preferredWidth: Tema.px(360)
                Layout.maximumWidth: Tema.px(360)
                Layout.preferredHeight: Tema.px(38)
                placeholderText: "Buscar título, director o reparto"
                placeholderTextColor: Tema.tenue
                color: Tema.crema
                selectionColor: Tema.etiqueta
                selectedTextColor: Tema.sobreEtiqueta
                font.family: Tema.texto
                font.pixelSize: Tema.px(15)
                leftPadding: Tema.px(14)
                rightPadding: Tema.px(14)
                verticalAlignment: TextInput.AlignVCenter
                onTextChanged: espera.restart()
                Keys.onEscapePressed: pagina.limpiarBusqueda()
                Keys.onDownPressed: { pagina.filtrar(text); grilla.forceActiveFocus() }
                Keys.onReturnPressed: { pagina.filtrar(text); grilla.forceActiveFocus() }
                Keys.onEnterPressed: { pagina.filtrar(text); grilla.forceActiveFocus() }
                background: Rectangle {
                    implicitHeight: Tema.px(38)
                    radius: Tema.px(3)
                    color: buscador.activeFocus ? Tema.caja : "transparent"
                    border.width: buscador.activeFocus ? Tema.px(2) : 1
                    border.color: buscador.activeFocus ? Tema.tubo : Qt.alpha(Tema.crema, 0.35)
                }
            }
            Row {
                Layout.preferredHeight: Tema.px(38)
                spacing: Tema.px(2)
                OpcionVistas { text: "Todas"; valor: "todas" }
                OpcionVistas { text: "Sin ver"; valor: "noVistas" }
                OpcionVistas { text: "Vistas"; valor: "vistas" }
            }
            // Filtro de incompletas activo: se quita desde acá o desde el menú
            Boton {
                visible: puente.catalogo.soloIncompletas
                Layout.preferredHeight: Tema.px(38)
                enBarra: true
                text: "Sin datos o portada"
                icono: "cerrar"
                focusPolicy: Qt.TabFocus
                onClicked: puente.catalogo.filtrarIncompletas(false)
            }
            Item { Layout.fillWidth: true }
            Text {
                id: sumadas
                visible: false
                color: Tema.crema
                font.family: Tema.texto
                font.pixelSize: Tema.px(14)
                Timer { id: ocultarSumadas; interval: 8000; onTriggered: sumadas.visible = false }
                Connections {
                    target: puente
                    function onAvisoDisco(texto) { pagina.avisar(texto) }
                    function onEscaneoTerminado() { puente.medirPendientes() }
                    function onImportacionTerminada(n) {
                        sumadas.text = n === 1 ? "Se sumó 1 película" : "Se sumaron " + n + " películas"
                        sumadas.visible = true
                        ocultarSumadas.restart()
                    }
                }
            }
            SelectorFiltro {
                id: selectorEpoca
                visible: periodos.length > 1
                Layout.preferredHeight: Tema.px(38)
                periodos: puente.catalogo.periodos
                periodo: puente.catalogo.periodo
                onElegido: (clave) => puente.catalogo.filtrarPeriodo(clave)
            }
            SelectorFiltro {
                id: selectorDuracion
                visible: periodos.length > 1
                Layout.preferredHeight: Tema.px(38)
                rotulo: "Duración"
                rotuloTodas: "Todas"
                periodos: puente.catalogo.duraciones
                periodo: puente.catalogo.duracion
                onElegido: (clave) => puente.catalogo.filtrarDuracion(clave)
            }
            SelectorPais {
                visible: paises.length > 1
                Layout.preferredHeight: Tema.px(38)
                paises: puente.catalogo.paises
                pais: puente.catalogo.pais
                onElegido: (clave) => puente.catalogo.filtrarPais(clave)
            }
            Boton {
                visible: puente.puedeRecomendar && pagina.sinFiltros
                Layout.preferredHeight: Tema.px(38)
                enBarra: true
                text: "Recomendación"
                focusPolicy: Qt.TabFocus
                // A la grilla y no a la ✕: un Enter de más gastaría la recomendación de esta apertura
                onClicked: { puente.recomendar(); grilla.forceActiveFocus() }
            }
            BotonMas {
                alinearDerecha: true
                enBarra: true
                focusPolicy: Qt.TabFocus
                avisar: puente.hayActualizacion
                KeyNavigation.down: grilla
                OpcionMenu {
                    text: "Escanear biblioteca"
                    icono: "escanear"
                    enabled: puente.hayBiblioteca
                    onTriggered: dialogo.iniciar()
                }
                OpcionMenu {
                    text: "Renovar portadas"
                    icono: "renovar"
                    enabled: !puente.escaneando && puente.hayBiblioteca
                    onTriggered: {
                        const n = puente.renovarPortadas()
                        sumadas.text = n === 0 ? "No hay portadas para renovar"
                                     : n === 1 ? "Se renovó 1 portada" : "Se renovaron " + n + " portadas"
                        sumadas.visible = true
                        ocultarSumadas.restart()
                    }
                }
                OpcionMenu {
                    visible: puente.cantidadSinVer > 0
                    text: "Marcar todas como vistas"
                    icono: "visto"
                    onTriggered: confirmarVistas.open()
                }
                OpcionMenu {
                    visible: puente.catalogo.soloIncompletas || puente.catalogo.cantidadIncompletas > 0
                    text: puente.catalogo.soloIncompletas
                          ? "Ver todas"
                          : "Sin datos o portada (" + puente.catalogo.cantidadIncompletas + ")"
                    icono: "editar"
                    onTriggered: puente.catalogo.filtrarIncompletas(!puente.catalogo.soloIncompletas)
                }
                OpcionMenu {
                    visible: puente.cantidadFaltantes > 0
                    text: "Faltantes (" + puente.cantidadFaltantes + ")"
                    icono: "faltantes"
                    onTriggered: pagina.StackView.view.push("Faltantes.qml")
                }
                OpcionMenu {
                    text: "Cambiar biblioteca…"
                    icono: "carpeta"
                    enabled: !puente.escaneando
                    onTriggered: biblioteca.iniciar()
                }
                OpcionMenu {
                    text: "Agregar disco…"
                    icono: "agregar-disco"
                    onTriggered: elegirDisco.open()
                }
                OpcionMenu {
                    text: "Discos…"
                    icono: "disco"
                    onTriggered: discos.iniciar()
                }
                OpcionMenu {
                    text: "Claves de API…"
                    icono: "editar"
                    onTriggered: claves.iniciar()
                }
                OpcionMenu {
                    // Desde el código no hay build que reemplazar
                    enabled: puente.puedeActualizar && !puente.buscandoActualizacion
                    text: "Buscar actualización"
                    icono: "actualizar"
                    avisar: puente.hayActualizacion
                    onTriggered: actualizacion.iniciar()
                }
                MenuSeparator {
                    contentItem: Rectangle { implicitHeight: 1; color: Tema.linea }
                }
                // Deshabilitado para que la navegación con teclado lo saltee
                MenuItem {
                    enabled: false
                    implicitHeight: Tema.px(32)
                    leftPadding: Tema.px(12)
                    contentItem: Text {
                        text: grilla.count === 1 ? "1 película" : grilla.count + " películas"
                        color: Tema.tenue
                        font.family: Tema.texto
                        font.pixelSize: Tema.px(14)
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: null
                }
            }
            BotonPantallaCompleta { enBarra: true }
        }
    }

    // Recomendación a pedido: una película sin ver, elegida al azar
    Rectangle {
        id: recomendacion
        readonly property var r: puente.recomendada
        visible: !!r.id && pagina.sinFiltros
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.topMargin: visible ? Tema.px(24) : 0
        anchors.leftMargin: Tema.px(40)
        anchors.rightMargin: Tema.px(40)
        height: visible ? Tema.px(208) : 0
        radius: Tema.px(4)
        color: zonaRecomendacion.containsMouse ? Tema.caja : Tema.estante
        border.width: 1
        border.color: Tema.linea

        MouseArea {
            id: zonaRecomendacion
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: pagina.abrir(recomendacion.r.id)
        }

        RowLayout {
            anchors.fill: parent
            anchors.margins: Tema.px(14)
            anchors.rightMargin: Tema.px(64)  // lugar para la ✕ de la esquina
            spacing: Tema.px(20)

            Rectangle {
                Layout.preferredWidth: Tema.px(120)
                Layout.preferredHeight: Tema.px(180)
                radius: Tema.px(2)
                color: Tema.caja
                clip: true
                Image {
                    anchors.fill: parent
                    source: recomendacion.r.poster || ""
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    sourceSize.width: 240
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                spacing: Tema.px(4)
                Text {
                    text: "Recomendación"
                    font.family: Tema.rotulo
                    font.pixelSize: Tema.px(13)
                    font.weight: Font.DemiBold
                    font.letterSpacing: 0.4
                    color: Tema.tenue
                }
                Text {
                    Layout.fillWidth: true
                    text: recomendacion.r.titulo || ""
                    elide: Text.ElideRight
                    font.family: Tema.rotulo
                    font.pixelSize: Tema.px(32)
                    font.weight: Font.Bold
                    color: Tema.crema
                }
                Text {
                    Layout.fillWidth: true
                    visible: text !== ""
                    text: [recomendacion.r.anio || "", recomendacion.r.genero,
                           Duracion.texto(recomendacion.r.duracion)].filter(x => x).join("   *   ")
                    wrapMode: Text.WordWrap
                    font.family: Tema.rotulo
                    font.pixelSize: Tema.px(15)
                    font.letterSpacing: 0.2
                    color: Tema.tenue
                }
            }
        }

        Boton {
            anchors.top: parent.top
            anchors.right: parent.right
            anchors.margins: Tema.px(8)
            soloIcono: true
            sinBorde: true
            icono: "cerrar"
            text: "Descartar"
            focusPolicy: Qt.TabFocus
            onClicked: puente.cerrarRecomendacion()
        }
    }

    GridView {
        id: grilla
        readonly property int columnas: Math.max(2, Math.floor((width - leftMargin - rightMargin) / Tema.px(184)))
        anchors.top: recomendacion.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        // Márgenes dentro del recorte, para que el halo del foco no se corte en los bordes
        leftMargin: Tema.px(40)
        rightMargin: Tema.px(12)
        topMargin: Tema.px(28)
        cellWidth: Math.floor((width - leftMargin - rightMargin) / columnas)
        cellHeight: Math.round((cellWidth - Tema.px(28)) * 1.5) + Tema.px(82)
        clip: true
        focus: true
        keyNavigationWraps: false
        model: puente.catalogo
        highlightFollowsCurrentItem: false
        // El mouse también cambia currentIndex al pasar por encima y no debe mover la vista
        property bool porMouse: false
        onCurrentIndexChanged: {
            if (porMouse || currentIndex < 0) return
            contentY = Desplazamiento.contentYParaVer(contentY, height, Math.floor(currentIndex / columnas) * cellHeight, cellHeight,
                                                      Tema.px(6), -topMargin, Math.max(-topMargin, contentHeight + bottomMargin - height))
        }
        ScrollBar.vertical: ScrollBar {}
        Keys.onReturnPressed: if (currentItem) pagina.abrir(currentItem.peliculaId)
        Keys.onEnterPressed: if (currentItem) pagina.abrir(currentItem.peliculaId)
        Keys.onEscapePressed: if (pagina.filtro !== "" || buscador.text !== "") pagina.limpiarBusqueda()

        delegate: Item {
            id: celda
            required property int index
            required property int peliculaId
            required property string titulo
            required property int anio
            required property string poster
            required property real progreso
            required property bool vista
            required property string disco
            readonly property bool encendida: GridView.isCurrentItem && (grilla.activeFocus || zona.containsMouse)
            width: grilla.cellWidth
            height: grilla.cellHeight

            Tarjeta {
                width: parent.width - Tema.px(28)
                titulo: celda.titulo
                anio: celda.anio
                poster: celda.poster
                progreso: celda.progreso
                vista: celda.vista
                disco: celda.disco
                encendida: celda.encendida
            }

            MouseArea {
                id: zona
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onEntered: { grilla.porMouse = true; grilla.currentIndex = celda.index; grilla.porMouse = false }
                onClicked: pagina.abrir(celda.peliculaId)
            }
        }
    }

    Text {
        visible: grilla.count === 0
        anchors.centerIn: parent
        text: pagina.filtro !== ""
              ? "Ninguna película coincide con «" + pagina.filtro + "».\nEsc para ver todas."
              : puente.catalogo.soloIncompletas
                ? "No hay películas sin datos o sin portada"
                  + (pagina.vistas !== "todas" || puente.catalogo.periodo !== "" || puente.catalogo.duracion !== ""
                     || puente.catalogo.pais !== "" ? " con estos filtros." : ".")
              : puente.catalogo.periodo !== "" || puente.catalogo.duracion !== "" || puente.catalogo.pais !== ""
                ? "No hay películas " + (pagina.vistas === "vistas" ? "vistas " : pagina.vistas === "noVistas" ? "sin ver " : "")
                  + [puente.catalogo.periodo !== "" ? "de " + selectorEpoca.etiqueta(puente.catalogo.periodo).toLowerCase() : "",
                     puente.catalogo.duracion !== "" ? "de " + selectorDuracion.etiqueta(puente.catalogo.duracion) : "",
                     puente.catalogo.pais !== "" ? "de " + puente.catalogo.pais : ""]
                    .filter(x => x).join(" y ") + "."
              : pagina.vistas === "vistas" ? "Todavía no marcaste ninguna película como vista."
              : pagina.vistas === "noVistas" ? "Ya viste todas las películas."
              : "Todavía no hay películas.\nTocá «…» › «Escanear biblioteca» para cargarlas."
        horizontalAlignment: Text.AlignHCenter
        lineHeight: 1.3
        font.family: Tema.texto
        font.pixelSize: Tema.px(16)
        color: Tema.tenue
    }

    DialogoEscaneo {
        id: dialogo
        onConfigurarClave: { close(); claves.iniciar() }
    }

    ElegirBiblioteca {
        id: biblioteca
        onCambiada: dialogo.iniciar()
        onCerrado: grilla.forceActiveFocus()
    }

    FolderDialog {
        id: elegirDisco
        title: "Elegir el disco (o su carpeta app) con Pelis"
        onAccepted: {
            const error = puente.agregarDisco(selectedFolder.toString())
            if (error) pagina.avisar(error)
            grilla.forceActiveFocus()
        }
        onRejected: grilla.forceActiveFocus()
    }

    DialogoDiscos {
        id: discos
        onCerrado: grilla.forceActiveFocus()
    }

    DialogoClaves {
        id: claves
        onEscanearPendientes: dialogo.iniciar()
        onCerrado: grilla.forceActiveFocus()
    }

    DialogoActualizacion {
        id: actualizacion
        onCerrado: grilla.forceActiveFocus()
    }

    Popup {
        id: confirmarVistas
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(Tema.px(520), parent.width - 48)
        padding: Tema.px(26)
        modal: true
        onOpened: cancelarVistas.forceActiveFocus()
        onClosed: grilla.forceActiveFocus()
        background: Rectangle {
            color: Tema.estante
            radius: Tema.px(4)
            border.width: 1
            border.color: Tema.linea
        }
        Overlay.modal: Rectangle { color: Qt.alpha(Tema.noche, 0.8) }

        ColumnLayout {
            width: confirmarVistas.availableWidth
            spacing: Tema.px(18)
            Text {
                text: "¿Marcar todas como vistas?"
                font.family: Tema.rotulo
                font.pixelSize: Tema.px(22)
                font.weight: Font.Bold
                color: Tema.crema
            }
            Text {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                lineHeight: 1.3
                text: (puente.cantidadSinVer === 1 ? "La película que falta ver queda marcada como vista."
                       : "Las " + puente.cantidadSinVer + " películas que faltan ver quedan marcadas como vistas.")
                      + " Para desmarcar una, hay que hacerlo desde su detalle."
                font.family: Tema.texto
                font.pixelSize: Tema.px(15)
                color: Tema.crema
            }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                spacing: Tema.px(12)
                Boton {
                    id: cancelarVistas
                    text: "Cancelar"
                    onClicked: confirmarVistas.close()
                }
                Boton {
                    principal: true
                    text: "Marcar todas"
                    onClicked: { confirmarVistas.close(); puente.marcarTodasVistas() }
                }
            }
        }
    }
}
