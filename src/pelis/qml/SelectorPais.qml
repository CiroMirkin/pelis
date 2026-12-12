import QtQuick
import QtQuick.Controls
import "paises.js" as Paises

// Filtro de país del catálogo que despliega las banderas en una cuadrícula de 5 columnas
AbstractButton {
    id: selector
    property var paises: []  // [{clave, etiqueta}], armados en Python
    property string pais: ""
    signal elegido(string clave)

    readonly property int columnas: 5
    readonly property real celda: Tema.px(48)

    implicitHeight: Tema.px(38)
    leftPadding: Tema.px(14)
    rightPadding: Tema.px(10)
    focusPolicy: Qt.TabFocus
    hoverEnabled: true
    onClicked: lista.visible ? lista.close() : lista.open()
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
    Keys.onDownPressed: lista.open()

    component Bandera: Item {
        id: bandera
        property string nombre
        readonly property string codigo: Paises.codigo(nombre)
        implicitWidth: codigo ? imagen.width : texto.implicitWidth
        implicitHeight: codigo ? imagen.height : texto.implicitHeight
        Image {
            id: imagen
            anchors.centerIn: parent
            visible: bandera.codigo !== ""
            source: visible ? "banderas/" + bandera.codigo + ".svg" : ""
            sourceSize: Qt.size(Tema.px(28), Tema.px(21))
        }
        // Un país sin bandera en banderas/ se muestra por su nombre
        Text {
            id: texto
            anchors.centerIn: parent
            width: Math.min(implicitWidth, selector.celda - Tema.px(4))
            visible: bandera.codigo === ""
            text: bandera.nombre
            elide: Text.ElideRight
            font.family: Tema.rotulo
            font.pixelSize: Tema.px(11)
            color: Tema.crema
        }
    }

    contentItem: Row {
        spacing: Tema.px(6)
        Text {
            visible: selector.pais === ""
            anchors.verticalCenter: parent.verticalCenter
            text: "País"
            font.family: Tema.rotulo
            font.pixelSize: Tema.px(15)
            font.weight: Font.DemiBold
            font.letterSpacing: 0.2
            color: Tema.crema
        }
        Bandera {
            visible: selector.pais !== ""
            anchors.verticalCenter: parent.verticalCenter
            nombre: selector.pais
        }
        Image {
            anchors.verticalCenter: parent.verticalCenter
            source: "iconos/abajo.svg"
            sourceSize: Qt.size(Tema.px(16), Tema.px(16))
            rotation: lista.visible ? 180 : 0
        }
    }

    ToolTip.visible: selector.hovered && selector.pais !== "" && !lista.visible
    ToolTip.text: selector.pais
    ToolTip.delay: 300

    background: Item {
        Rectangle {
            visible: selector.visualFocus
            anchors.fill: parent
            anchors.margins: -Tema.px(4)
            radius: Tema.px(6)
            color: "transparent"
            border.width: Tema.px(3)
            border.color: Tema.tubo
        }
        Rectangle {
            anchors.fill: parent
            radius: Tema.px(3)
            color: selector.down || lista.visible ? Tema.linea : selector.hovered ? Tema.caja : "transparent"
        }
    }

    Popup {
        id: lista
        y: selector.height + Tema.px(6)
        // Con margen, Qt corre la cuadrícula hacia la izquierda si no entra a la derecha de la ventana
        margins: Tema.px(6)
        width: selector.columnas * selector.celda + leftPadding + rightPadding
        height: Math.min(todos.height + grilla.contentHeight + topPadding + bottomPadding, Tema.px(380))
        padding: Tema.px(6)
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
        onOpened: {
            grilla.arribaEnBorde = false
            grilla.currentIndex = Math.max(0, selector.paises.findIndex(o => o.clave === selector.pais))
            grilla.positionViewAtIndex(grilla.currentIndex, GridView.Contain)
            grilla.forceActiveFocus()
        }
        onClosed: selector.forceActiveFocus()
        background: Rectangle {
            color: Tema.estante
            radius: Tema.px(4)
            border.width: 1
            border.color: Tema.linea
        }

        function elegir(clave) {
            selector.elegido(clave)
            lista.close()
        }

        Rectangle {
            id: todos
            width: parent.width
            height: Tema.px(34)
            radius: Tema.px(3)
            color: zonaTodos.containsMouse ? Tema.caja : "transparent"
            Rectangle {
                visible: selector.pais === ""
                anchors.left: parent.left
                anchors.leftMargin: Tema.px(10)
                anchors.verticalCenter: parent.verticalCenter
                width: Tema.px(8)
                height: width
                color: Tema.etiqueta
            }
            Text {
                anchors.left: parent.left
                anchors.leftMargin: Tema.px(28)
                anchors.verticalCenter: parent.verticalCenter
                text: "Todos"
                font.family: Tema.rotulo
                font.pixelSize: Tema.px(16)
                font.letterSpacing: 0.3
                font.bold: selector.pais === ""
                color: Tema.crema
            }
            MouseArea {
                id: zonaTodos
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: lista.elegir("")
            }
        }

        GridView {
            id: grilla
            anchors.top: todos.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            clip: true
            cellWidth: selector.celda
            cellHeight: selector.celda * 0.8
            model: selector.paises
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
            Keys.onReturnPressed: lista.elegir(selector.paises[currentIndex].clave)
            Keys.onEnterPressed: lista.elegir(selector.paises[currentIndex].clave)
            Keys.onDeletePressed: lista.elegir("")
            Keys.onEscapePressed: lista.close()
            // En la primera fila, la primera ↑ avisa y la segunda cierra
            property bool arribaEnBorde: false
            onCurrentIndexChanged: arribaEnBorde = false
            Keys.onUpPressed: {
                if (currentIndex >= selector.columnas) moveCurrentIndexUp()
                else if (arribaEnBorde) lista.close()
                else arribaEnBorde = true
            }

            delegate: Rectangle {
                id: celda
                required property int index
                required property var modelData
                readonly property bool elegida: modelData.clave === selector.pais
                width: grilla.cellWidth
                height: grilla.cellHeight
                radius: Tema.px(3)
                color: zona.containsMouse || (celda.GridView.isCurrentItem && grilla.activeFocus) ? Tema.caja : "transparent"
                border.width: celda.elegida ? Tema.px(2) : 0
                border.color: Tema.etiqueta

                Bandera { anchors.centerIn: parent; nombre: celda.modelData.clave }
                MouseArea {
                    id: zona
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: lista.elegir(celda.modelData.clave)
                }
                ToolTip.visible: zona.containsMouse
                ToolTip.text: celda.modelData.etiqueta
                ToolTip.delay: 300
            }
        }
    }
}
