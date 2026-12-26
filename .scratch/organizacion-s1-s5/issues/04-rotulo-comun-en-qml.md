# 04: Un Rotulo común para Detalle y Editar (S5)

**Qué construye:** Un componente QML nuevo, `Rotulo`, con la tipografía, el tamaño, el peso y el color que hoy repiten Detalle y Editar. Detalle agrega en el lugar de uso la alineación arriba y el margen superior que solo él necesita. Se registra en el `qmldir` del módulo QML y se borran los dos componentes inline.

**Bloqueado por:** Ninguno (puede empezar de inmediato)

Status: done

- [x] Existe el componente común registrado en el `qmldir`, con tipografía, tamaño, peso y color compartidos.
- [x] Detalle y Editar usan el componente común y ya no definen su propio `Rotulo` inline.
- [x] Detalle conserva la alineación arriba y el margen superior en los lugares donde los necesitaba.
- [x] Se revisa que el `letterSpacing` de 0.3 no sea un espaciado pensado para mayúsculas y cumpla las reglas de UI.
- [x] Verificado en la app: los rótulos de Detalle y de Editar se ven iguales y el resto de la interfaz no cambia.
- [x] La suite completa pasa y el grafo de imports no suma ciclos.
