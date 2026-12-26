import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import QtMultimedia

Page {
    id: pagina
    required property int peliculaId
    // Posición pedida en ms (ej. «Ir a» del visor) que la vuelve una Visita, o -1 para seguir desde el progreso.
    // Qué se guarda y desde dónde arranca lo decide reproduccion.py.
    property real inicio: -1
    property var info: ({})
    // 0 = ninguno, 1 = externo, 2 = embebido
    property int modoSubs: 0
    property int revisionExterno: 0
    property bool controlesVisibles: true
    readonly property bool reproduciendo: player.playbackState === MediaPlayer.PlayingState

    background: Rectangle { color: "black" }

    function formatear(ms) {
        const s = Math.floor(ms / 1000)
        const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60
        return (h > 0 ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(s % 60).padStart(2, "0")
    }

    function pista(md) {
        return { idioma: md.stringValue(MediaMetaData.Language), titulo: md.stringValue(MediaMetaData.Title) }
    }

    // Nombres en español para las pistas; QtMultimedia los da en inglés
    readonly property var idiomas: ({
        "es": "Español", "en": "Inglés", "Spanish": "Español", "English": "Inglés", "French": "Francés",
        "Italian": "Italiano", "German": "Alemán", "Portuguese": "Portugués", "Japanese": "Japonés",
        "Korean": "Coreano", "Chinese": "Chino", "Russian": "Ruso", "Ukrainian": "Ucraniano",
        "Polish": "Polaco", "Dutch": "Neerlandés", "Swedish": "Sueco", "Danish": "Danés",
        "Norwegian": "Noruego", "Finnish": "Finlandés", "Turkish": "Turco", "Hindi": "Hindi",
        "Persian": "Persa", "Arabic": "Árabe", "Hebrew": "Hebreo", "Greek": "Griego"
    })

    function opcionPista(md, i, base) {
        const p = pista(md)
        return { nombre: idiomas[p.idioma] || p.idioma || base + " " + (i + 1), detalle: p.titulo }
    }

    readonly property var opcionesAudio: player.audioTracks.map((md, i) => opcionPista(md, i, "Pista"))
    readonly property var opcionesSubs: [{ nombre: "Sin subtítulos", detalle: "" }]
        .concat((info.externos || []).map(n => ({ nombre: idiomas[puente.reproduccion.idiomaDe(n)] || "Archivo de subtítulos", detalle: n })))
        .concat(player.subtitleTracks.map((md, i) => opcionPista(md, i, "Subtítulo")))
    property int indiceSubs: 0

    // Hora estimada de fin: ahora + lo que falta. Pausado, el reloj sigue y la hora se corre.
    property date ahora: new Date()
    Timer { interval: 1000; repeat: true; running: pagina.activa; onTriggered: pagina.ahora = new Date() }
    readonly property string horaFin: player.duration > 0
        ? Qt.formatTime(new Date(ahora.getTime() + Math.max(0, player.duration - player.position)), "HH:mm") : ""
    readonly property string faltan: {
        if (player.duration <= 0) return ""
        const min = Math.ceil(Math.max(0, player.duration - player.position) / 60000)
        return Math.floor(min / 60) + ":" + String(min % 60).padStart(2, "0")
    }
    readonly property string horaActual: Qt.formatTime(pagina.ahora, "HH:mm")

    function alternarPausa() {
        reproduciendo ? player.pause() : player.play()
    }

    function salir() {
        puente.reproduccion.reproduccionSalio(player.position)
        player.stop()
        pagina.StackView.view.pop()
    }

    function abrirPistas() { panel.open() }

    function saltar(ms) {
        player.position = Math.max(0, Math.min(player.duration, player.position + ms))
        mostrarControles()
    }

    function cambiarVolumen(delta) {
        puente.reproduccion.volumen = Math.max(0, Math.min(1, Math.round((puente.reproduccion.volumen + delta) * 20) / 20))
        puente.reproduccion.silenciado = false
        mostrarControles()
    }

    function mostrarControles() {
        controlesVisibles = true
        ocultar.restart()
    }

    // índice del combo: 0 = ninguno, luego externos, luego embebidos
    function elegirSubs(indice) {
        const nExt = info.externos.length
        errorSubs.text = ""
        if (indice <= 0) {
            modoSubs = 0
            puente.reproduccion.cargarExterno(-1)
            player.activeSubtitleTrack = -1
        } else if (indice <= nExt) {
            modoSubs = 1
            player.activeSubtitleTrack = -1
            errorSubs.text = puente.reproduccion.cargarExterno(indice - 1)
        } else {
            modoSubs = 2
            puente.reproduccion.cargarExterno(-1)
            player.activeSubtitleTrack = indice - 1 - nExt
        }
        revisionExterno++
        indiceSubs = indice
    }

    // QtMultimedia vuelve a emitir LoadedMedia al cambiar de pista entonces la sesión contesta {} desde la segunda carga
    function cargaInicial() {
        const arranque = puente.reproduccion.reproduccionCargo(player.duration)
        if (arranque.desde === undefined)
            return
        const e = puente.reproduccion.eleccionInicial(player.audioTracks.map(pista), player.subtitleTracks.map(pista))
        if (e.audio >= 0)
            player.activeAudioTrack = e.audio
        if (e.subTipo === "externo")
            elegirSubs(1 + e.subIndice)
        else if (e.subTipo === "embebido")
            elegirSubs(1 + info.externos.length + e.subIndice)
        else
            elegirSubs(0)
        if (arranque.desde > 0)
            player.position = arranque.desde
        arranque.pausada ? player.pause() : player.play()
    }

    Component.onCompleted: {
        info = puente.reproduccion.abrir(peliculaId, inicio)
        player.source = info.url
    }

    // QtMultimedia no pide que la pantalla siga encendida mientras reproduce
    onReproduciendoChanged: puente.mantenerPantalla(reproduciendo)
    // Por si la página se cierra sin pasar por salir(): ahí no llega el cambio de reproduciendo.
    // Es el único lugar que recarga el catálogo al volver (pausar solo guarda el progreso).
    // Cerrar la app con el reproductor abierto también cuenta como salir y se avisa acá y no en
    // onDestruction porque ahí el player ya no es confiable
    Connections {
        target: Window.window
        function onClosing() { puente.reproduccion.reproduccionSalio(player.position) }
    }

    Component.onDestruction: {
        puente.mantenerPantalla(false)
        puente.reproduccion.salioDelReproductor()
    }

    MediaPlayer {
        id: player
        videoOutput: video
        audioOutput: AudioOutput {
            // El deslizador va en escala de percepción; la salida espera amplitud lineal
            volume: Math.pow(puente.reproduccion.volumen, 3)
            muted: puente.reproduccion.silenciado
        }
        onErrorOccurred: (error, errorString) => { errorVideo.text = "No se pudo reproducir: " + errorString }
        onMediaStatusChanged: {
            if (mediaStatus === MediaPlayer.LoadedMedia)
                pagina.cargaInicial()
            else if (mediaStatus === MediaPlayer.EndOfMedia)
                puente.reproduccion.reproduccionTermino()
        }
        onPlaybackStateChanged: {
            if (playbackState === MediaPlayer.PlayingState)
                puente.reproduccion.reproduccionReanudo()
            if (playbackState === MediaPlayer.PausedState) {
                puente.reproduccion.reproduccionPauso(player.position)
                pagina.mostrarControles()
            }
        }
    }

    VideoOutput {
        id: video
        anchors.fill: parent
    }

    // Overlay propio de subtítulos externos. Los embebidos los dibuja el VideoOutput: pasar los
    // frames por un sink intermedio para quitarles el texto los copiaba a RAM y la peli se trababa.
    Item {
        id: subsExternos
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: pagina.controlesVisibles ? barra.height + 16 : 48
        width: parent.width * 0.85
        height: textoSubs.height
        readonly property real tamano: Math.max(20, pagina.height / 24) * puente.reproduccion.subsTamano
        // Contorno negro fijo de 5 px que se dibuja con copias desplazadas porque el Text.Outline de Qt es de 1 px
        readonly property real grosor: 5
        readonly property string contenido: pagina.modoSubs === 1 ? (pagina.revisionExterno, puente.reproduccion.textoEn(player.position)) : ""

        component Linea: Text {
            width: subsExternos.width
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.family: Tema.texto
            font.bold: true
            font.pixelSize: subsExternos.tamano
            text: subsExternos.contenido
        }

        Repeater {
            model: 16
            Linea {
                required property int index
                color: "black"
                x: Math.round(Math.cos(index * Math.PI / 8) * subsExternos.grosor)
                y: Math.round(Math.sin(index * Math.PI / 8) * subsExternos.grosor)
            }
        }
        Linea { id: textoSubs; color: puente.reproduccion.subsColor }
    }

    Label {
        id: errorVideo
        anchors.centerIn: parent
        width: parent.width * 0.8
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        color: Tema.alerta
        font.family: Tema.texto
        font.pixelSize: Tema.px(20)
    }

    // Aviso de captura: arriba al centro, sin caja, se desvanece solo y no muestra los controles.
    // «Capturando…» queda fijo desde que se aprieta hasta que el archivo está escrito.
    Text {
        id: avisoCaptura
        anchors.top: parent.top
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.topMargin: Tema.px(24)
        opacity: 0
        style: Text.Outline
        styleColor: "black"
        font.family: Tema.rotulo
        font.pixelSize: Tema.px(15)
        font.letterSpacing: 0.2
        SequentialAnimation {
            id: fundidoCaptura
            PropertyAction { target: avisoCaptura; property: "opacity"; value: 1 }
            PauseAnimation { duration: 900 }
            NumberAnimation { target: avisoCaptura; property: "opacity"; to: 0; duration: 600 }
        }
    }

    function capturar() {
        fundidoCaptura.stop()
        avisoCaptura.text = "Capturando…"
        avisoCaptura.color = Tema.tenue
        avisoCaptura.opacity = 1
        puente.reproduccion.capturar(video.videoSink, player.position)
    }

    Connections {
        target: puente
        function onDiscoSacado(etiqueta) {
            player.pause()
            errorVideo.text = "Se sacó el disco " + etiqueta
        }
    }

    Connections {
        target: puente.reproduccion
        function onCapturaGuardada(ok) {
            avisoCaptura.text = ok ? "Captura" : "Captura fallida"
            avisoCaptura.color = ok ? Tema.tenue : Tema.alerta
            fundidoCaptura.restart()
        }
    }

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: pagina.controlesVisibles ? Qt.ArrowCursor : Qt.BlankCursor
        onPositionChanged: pagina.mostrarControles()
        onClicked: pagina.alternarPausa()
        onDoubleClicked: botonPantalla.alternar()
    }

    Timer {
        id: ocultar
        interval: 3000
        running: true
        onTriggered: {
            if (pagina.reproduciendo && !hoverArriba.hovered && !hoverBarra.hovered && !panel.visible)
                pagina.controlesVisibles = false
            else
                restart()
        }
    }

    // Barra superior: volver y título
    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: Tema.px(68)
        opacity: pagina.controlesVisibles ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 200 } }
        gradient: Gradient {
            GradientStop { position: 0; color: "#cc000000" }
            GradientStop { position: 1; color: "transparent" }
        }
        HoverHandler { id: hoverArriba }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: Tema.px(32)
            anchors.rightMargin: Tema.px(32)
            spacing: Tema.px(20)
            Boton { text: "Volver"; icono: "volver"; focusPolicy: Qt.NoFocus; onClicked: pagina.salir() }
            Text {
                Layout.fillWidth: true
                text: pagina.info.titulo || ""
                elide: Text.ElideRight
                font.family: Tema.rotulo
                font.pixelSize: Tema.px(20)
                font.weight: Font.Bold
                color: Tema.crema
            }
            BotonPantallaCompleta { id: botonPantalla }
        }
    }

    // Barra inferior: controles
    Rectangle {
        id: barra
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: Tema.px(124)
        opacity: pagina.controlesVisibles ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 200 } }
        gradient: Gradient {
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 1; color: "#dd000000" }
        }
        HoverHandler { id: hoverBarra }

        ColumnLayout {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.leftMargin: Tema.px(32)
            anchors.rightMargin: Tema.px(32)
            anchors.bottomMargin: Tema.px(14)
            spacing: Tema.px(4)

            RowLayout {
                Layout.fillWidth: true
                Text { Layout.alignment: Qt.AlignBottom; Layout.preferredHeight: seek.height; verticalAlignment: Text.AlignVCenter; text: pagina.formatear(player.position); color: Tema.crema; font.family: Tema.rotulo; font.pixelSize: Tema.px(15); font.features: { "tnum": 1 } }
                Slider {
                    id: seek
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignBottom
                    from: 0
                    to: Math.max(1, player.duration)
                    value: pressed ? value : player.position
                    onMoved: player.position = value
                }
                Text { Layout.alignment: Qt.AlignBottom; Layout.preferredHeight: seek.height; verticalAlignment: Text.AlignVCenter; text: pagina.formatear(player.duration); color: Tema.tenue; font.family: Tema.rotulo; font.pixelSize: Tema.px(15); font.features: { "tnum": 1 } }
                Column {
                    Layout.alignment: Qt.AlignBottom
                    Layout.leftMargin: Tema.px(10)
                    spacing: 1
                    // La hora actual no depende de la película entonces se ve aunque falte la duración
                    Text {
                        text: "Hora: " + pagina.horaActual
                        color: Tema.tenue
                        font.family: Tema.rotulo
                        font.pixelSize: Tema.px(15)
                        font.letterSpacing: 0.2
                        font.features: { "tnum": 1 }
                    }
                    Text {
                        visible: pagina.horaFin !== ""
                        text: "Termina " + pagina.horaFin
                        color: Tema.tenue
                        font.family: Tema.rotulo
                        font.pixelSize: Tema.px(15)
                        font.letterSpacing: 0.2
                        font.features: { "tnum": 1 }
                    }
                    Text {
                        visible: pagina.faltan !== ""
                        text: "Faltan: " + pagina.faltan
                        color: Tema.tenue
                        font.family: Tema.rotulo
                        font.pixelSize: Tema.px(15)
                        font.letterSpacing: 0.2
                        font.features: { "tnum": 1 }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                Boton {
                    soloIcono: true
                    principal: true
                    icono: pagina.reproduciendo ? "pausa" : "play"
                    text: pagina.reproduciendo ? "Pausa" : "Reproducir"
                    focusPolicy: Qt.NoFocus
                    onClicked: pagina.alternarPausa()
                }
                Boton {
                    Layout.leftMargin: Tema.px(12)
                    soloIcono: true
                    icono: puente.reproduccion.silenciado || puente.reproduccion.volumen === 0 ? "silencio" : "volumen"
                    text: puente.reproduccion.silenciado ? "Activar sonido" : "Silenciar"
                    focusPolicy: Qt.NoFocus
                    onClicked: puente.reproduccion.silenciado = !puente.reproduccion.silenciado
                }
                Slider {
                    Layout.preferredWidth: Tema.px(120)
                    from: 0
                    to: 1
                    focusPolicy: Qt.NoFocus
                    value: pressed ? value : (puente.reproduccion.silenciado ? 0 : puente.reproduccion.volumen)
                    onMoved: { puente.reproduccion.volumen = value; puente.reproduccion.silenciado = false }
                }
                Text {
                    Layout.preferredWidth: Tema.px(44)
                    text: puente.reproduccion.silenciado ? "—" : Math.round(puente.reproduccion.volumen * 100) + "%"
                    color: Tema.tenue
                    font.family: Tema.rotulo
                    font.pixelSize: Tema.px(15)
                    font.features: { "tnum": 1 }
                }
                Text { id: errorSubs; color: Tema.alerta; font.family: Tema.texto; font.pixelSize: Tema.px(13); Layout.fillWidth: true; elide: Text.ElideRight }
                Boton {
                    id: botonPistas
                    icono: "pistas"
                    text: "Audio y subtítulos"
                    focusPolicy: Qt.NoFocus
                    onClicked: panel.visible ? panel.close() : panel.open()
                }
            }
        }
    }

    // Se usa esta capa en vez de CloseOnPressOutside para que el toque no llegue al video (no pausa ni muestra controles) y para que el botón del panel siga siendo interruptor, porque con el popup cerrando por fuera el click del botón lo reabría
    MouseArea {
        anchors.fill: parent
        visible: panel.visible
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        z: 1
        onClicked: panel.close()
    }

    // Panel de audio y subtítulos sobre la barra
    Popup {
        id: panel
        // Deja libre la barra superior (68) y la de controles con 24 de aire
        readonly property int alturaMaxima: pagina.height - Tema.px(68) - barra.height - Tema.px(24)
        x: pagina.width - width - Tema.px(32)
        y: barra.y - height + Tema.px(8)
        width: Math.min(Tema.px(560), pagina.width - Tema.px(64))
        height: Math.min(contenidoPanel.implicitHeight + topPadding + bottomPadding, alturaMaxima)
        padding: Tema.px(20)
        closePolicy: Popup.CloseOnEscape
        background: Rectangle {
            color: Qt.alpha(Tema.estante, 0.97)
            radius: Tema.px(4)
            border.width: 1
            border.color: Tema.linea
        }

        component Lista: ColumnLayout {
            id: lista
            property string titulo
            property var opciones: []
            property int actual: -1
            signal elegida(int indice)
            spacing: Tema.px(2)

            Text {
                text: lista.titulo
                bottomPadding: Tema.px(8)
                font.family: Tema.rotulo
                font.pixelSize: Tema.px(14)
                font.weight: Font.DemiBold
                font.letterSpacing: 0.4
                color: Tema.tenue
            }
            Repeater {
                model: lista.opciones
                delegate: Rectangle {
                    required property int index
                    required property var modelData
                    readonly property bool elegida: index === lista.actual
                    Layout.fillWidth: true
                    implicitHeight: renglon.implicitHeight + Tema.px(14)
                    radius: Tema.px(3)
                    color: zona.containsMouse ? Tema.caja : "transparent"

                    Rectangle {
                        anchors.left: parent.left
                        anchors.leftMargin: Tema.px(8)
                        anchors.verticalCenter: parent.verticalCenter
                        width: Tema.px(8)
                        height: width
                        color: Tema.etiqueta
                        visible: parent.elegida
                    }
                    Column {
                        id: renglon
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.leftMargin: Tema.px(26)
                        anchors.rightMargin: Tema.px(8)
                        anchors.verticalCenter: parent.verticalCenter
                        Text {
                            width: parent.width
                            text: modelData.nombre
                            elide: Text.ElideRight
                            font.family: Tema.texto
                            font.pixelSize: Tema.px(15)
                            font.bold: parent.parent.elegida
                            color: Tema.crema
                        }
                        Text {
                            visible: !!modelData.detalle
                            width: parent.width
                            text: modelData.detalle || ""
                            elide: Text.ElideMiddle
                            font.family: Tema.texto
                            font.pixelSize: Tema.px(12)
                            color: Tema.tenue
                        }
                    }
                    MouseArea {
                        id: zona
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: lista.elegida(index)
                    }
                }
            }
        }

        // Estilo de subtítulos: global, se guarda en preferencias.ini
        readonly property int porcentaje: Math.round(puente.reproduccion.subsTamano * 100)
        readonly property int porcentajeMinimo: 50
        readonly property int porcentajeMaximo: 200
        readonly property var colores: ["#ffffff", "#ffe14d", "#66e0ff", "#7dff8a", "#ff9ad5"]
        function cambiarTamano(paso) {
            puente.reproduccion.subsTamano = Math.max(porcentajeMinimo, Math.min(porcentajeMaximo, porcentaje + paso)) / 100
        }

        component Rotulo: Text {
            font.family: Tema.rotulo
            font.pixelSize: Tema.px(14)
            font.weight: Font.DemiBold
            font.letterSpacing: 0.4
            color: Tema.tenue
        }

        contentItem: ColumnLayout {
            id: contenidoPanel
            spacing: Tema.px(16)
            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: Tema.px(24)
                ScrollView {
                    id: scrollAudio
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 1
                    clip: true
                    contentWidth: availableWidth
                    ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                    Lista {
                        width: scrollAudio.availableWidth
                        titulo: "Audio"
                        opciones: pagina.opcionesAudio
                        actual: Math.max(0, player.activeAudioTrack)
                        onElegida: (i) => player.activeAudioTrack = i
                    }
                }
                Rectangle { Layout.fillHeight: true; width: 1; color: Tema.linea }
                ScrollView {
                    id: scrollSubs
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 1
                    clip: true
                    contentWidth: availableWidth
                    ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                    Lista {
                        width: scrollSubs.availableWidth
                        titulo: "Subtítulos"
                        opciones: pagina.opcionesSubs
                        actual: pagina.indiceSubs
                        onElegida: (i) => pagina.elegirSubs(i)
                    }
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: Tema.linea }
            RowLayout {
                Layout.fillWidth: true
                spacing: Tema.px(12)
                Rotulo { text: "Tamaño" }
                Boton {
                    text: "−"
                    enabled: panel.porcentaje > panel.porcentajeMinimo
                    focusPolicy: Qt.NoFocus
                    onClicked: panel.cambiarTamano(-2)
                }
                Text {
                    Layout.preferredWidth: Tema.px(52)
                    horizontalAlignment: Text.AlignHCenter
                    text: panel.porcentaje + "%"
                    font.family: Tema.rotulo
                    font.pixelSize: Tema.px(16)
                    font.features: { "tnum": 1 }
                    color: Tema.crema
                }
                Boton {
                    text: "+"
                    enabled: panel.porcentaje < panel.porcentajeMaximo
                    focusPolicy: Qt.NoFocus
                    onClicked: panel.cambiarTamano(2)
                }
                Item { Layout.fillWidth: true }
                Rotulo { text: "Color" }
                Repeater {
                    model: panel.colores
                    delegate: Rectangle {
                        required property string modelData
                        readonly property bool elegido: modelData.toLowerCase() === puente.reproduccion.subsColor.toLowerCase()
                        width: Tema.px(26)
                        height: width
                        radius: width / 2
                        color: modelData
                        border.width: elegido ? Tema.px(3) : 1
                        border.color: elegido ? Tema.etiqueta : Tema.linea
                        MouseArea {
                            anchors.fill: parent
                            anchors.margins: -Tema.px(4)
                            cursorShape: Qt.PointingHandCursor
                            onClicked: puente.reproduccion.subsColor = parent.modelData
                        }
                    }
                }
            }
            Text {
                visible: pagina.modoSubs === 2
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: "Los subtítulos que vienen dentro del archivo usan su propio estilo; el tamaño y el color se aplican a los externos."
                font.family: Tema.texto
                font.pixelSize: Tema.px(13)
                color: Tema.tenue
            }
        }
    }

    readonly property bool activa: pagina.StackView.status === StackView.Active
    Shortcut { enabled: pagina.activa; sequence: "Space"; onActivated: { pagina.alternarPausa(); pagina.mostrarControles() } }
    Shortcut { enabled: pagina.activa; sequence: "Left"; onActivated: pagina.saltar(-10000) }
    Shortcut { enabled: pagina.activa; sequence: "Right"; onActivated: pagina.saltar(10000) }
    Shortcut { enabled: pagina.activa; sequence: "Ctrl+Left"; onActivated: pagina.saltar(-60000) }
    Shortcut { enabled: pagina.activa; sequence: "Ctrl+Right"; onActivated: pagina.saltar(60000) }
    Shortcut { enabled: pagina.activa; sequence: "Up"; onActivated: pagina.cambiarVolumen(0.05) }
    Shortcut { enabled: pagina.activa; sequence: "Down"; onActivated: pagina.cambiarVolumen(-0.05) }
    Shortcut { enabled: pagina.activa; sequence: "M"; onActivated: { puente.reproduccion.silenciado = !puente.reproduccion.silenciado; pagina.mostrarControles() } }
    Shortcut { enabled: pagina.activa; sequence: "F"; onActivated: botonPantalla.alternar() }
    Shortcut { enabled: pagina.activa && !panel.visible && !info.soloLectura; sequence: "."; autoRepeat: false; onActivated: pagina.capturar() }
    // Retroceso siempre vuelve y no hace antes lo que hace Esc, como cerrar el panel o salir de pantalla completa
    Shortcut { enabled: pagina.activa; sequence: "Backspace"; onActivated: pagina.salir() }
    Shortcut {
        enabled: pagina.activa
        sequence: "Esc"
        onActivated: panel.visible ? panel.close() : botonPantalla.completa ? botonPantalla.alternar() : pagina.salir()
    }
}
