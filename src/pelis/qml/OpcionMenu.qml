import QtQuick
import QtQuick.Controls

// Opción de un BotonMas: ícono (opcional) y texto en rótulo
MenuItem {
    id: opcion
    property string icono: ""
    property bool avisar: false
    implicitHeight: visible ? Tema.px(40) : 0
    opacity: enabled ? 1 : 0.4
    leftPadding: Tema.px(12)
    rightPadding: Tema.px(16)
    // Sin esto, las flechas del menú también se detienen en las opciones ocultas
    focusPolicy: visible ? Qt.StrongFocus : Qt.NoFocus
    Keys.onUpPressed: (event) => event.accepted = opcion.menu ? opcion.menu.arriba(opcion) : false
    contentItem: Row {
        spacing: Tema.px(10)
        Image {
            anchors.verticalCenter: parent.verticalCenter
            source: opcion.icono ? "iconos/" + opcion.icono + ".svg" : ""
            width: Tema.px(18)
            sourceSize: Qt.size(Tema.px(18), Tema.px(18))
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: opcion.text
            font.family: Tema.rotulo
            font.pixelSize: Tema.px(16)
            font.letterSpacing: 0.3
            color: Tema.crema
        }
        Rectangle {
            visible: opcion.avisar
            anchors.verticalCenter: parent.verticalCenter
            width: Tema.px(9); height: width; radius: width / 2
            color: Tema.etiqueta
        }
    }
    background: Rectangle {
        radius: Tema.px(3)
        color: opcion.highlighted || opcion.down ? Tema.caja : "transparent"
    }
}
