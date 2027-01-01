// What you see on top of the warehouse: printed slips, like the ones in a real one. H hides them.
import QtQuick 2.15
import QtQuick.Layouts 1.15

Item {
  id: root
  Layout.minimumWidth: 520
  Layout.minimumHeight: 520
  anchors.fill: parent

  property bool there: false      // a warehouse is open
  property string number: ""      // the mission
  property string name: ""
  property string task: ""
  property string signCode: ""
  property string signName: ""
  property color signColor: ink
  property var box: null          // the box that you clicked on
  property string boxText: ""
  property int shown: 0           // 0: everything, 1: without the keys, 2: nothing
  property bool paused: false
  property int said: -1
  property int speed: -1
  property string drive: ""       // m/s, with the keys
  readonly property color ink: "#1C2026"
  readonly property color paper: "#F6F6F2"
  readonly property var views: ["", "1  Free camera. Press 1 again for the start", "2  Behind the robot", "3  Robot eyes", "4  From above"]

  FontLoader { id: bold; source: "fonts/Inter-Bold.otf" }
  FontLoader { id: medium; source: "fonts/Inter-Medium.otf" }

  component Words: Text { color: root.ink; font { family: medium.name; weight: Font.Medium; pixelSize: 13 } }
  component Strong: Text { color: root.ink; font { family: bold.name; weight: Font.Bold; pixelSize: 17 } }
  component Line: Rectangle { color: root.ink; height: 1; width: parent ? parent.width : 0 }
  component Slip: Rectangle { color: root.paper; border { color: root.ink; width: 1 } }

  ListModel { id: numbers }       // Time, Best, Places, Bumps

  // The news comes 5 times per second. Only what is really new may touch the window, or the notes flicker.
  function read(news) {
    there = true
    number = news.number
    name = news.name
    task = news.task
    signCode = news.sign ? news.sign.code : ""
    signName = news.sign ? news.sign.name : ""
    if (news.sign) signColor = news.sign.color
    while (numbers.count > news.rows.length) numbers.remove(numbers.count - 1)
    for (var i = 0; i < news.rows.length; ++i) {
      if (i >= numbers.count) numbers.append({ head: news.rows[i][0], count: news.rows[i][1] })
      if (numbers.get(i).head !== news.rows[i][0]) numbers.setProperty(i, "head", news.rows[i][0])
      if (numbers.get(i).count !== news.rows[i][1]) numbers.setProperty(i, "count", news.rows[i][1])
    }
    var text = news.box ? JSON.stringify(news.box) : ""
    if (text !== boxText) { boxText = text; box = news.box || null }
    if (news.said !== said) {
      if (said >= 0 && news.say) note.show(news.say, 3200)
      said = news.said
    }
  }

  Connections {
    target: WarehousePanel
    function onNewState(json) { root.read(JSON.parse(json)) }
    function onNewView(view) { note.show(root.views[view], 1600) }
    function onNewShown(shown) { root.shown = shown }
    function onNewPace(text) { note.show(text, 1600) }
    function onNewDrive(speed) { root.drive = speed }
    function onNewSpeed(percent, paused) {
      root.speed = percent
      root.paused = paused
    }
  }

  // ---- the mission: number, name, what to do, and the numbers
  Slip {
    id: slip
    visible: root.shown < 2 && root.there
    x: 14; y: 14
    width: 252
    height: parts.height

    Column {
      id: parts
      width: parent.width

      Item {
        width: parent.width; height: 40
        Rectangle {
          id: badge
          visible: root.number !== ""
          width: visible ? 40 : 0; height: 40
          color: root.ink
          Strong { anchors.centerIn: parent; text: root.number; color: root.paper; font.pixelSize: 20 }
        }
        Strong {
          anchors { left: badge.right; leftMargin: 12; right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
          text: root.name
          elide: Text.ElideRight
        }
      }
      Line {}
      Item {
        id: todo
        readonly property bool sign: !root.paused && root.signCode !== ""
        width: parent.width
        height: Math.max(72, words.height + 22)  // always the same, so that nothing below jumps
        Words {
          id: words
          x: 12; y: todo.sign ? 10 : 11
          width: parent.width - 24
          text: root.paused ? "Paused. Press play at the bottom left." : root.task
          font.pixelSize: todo.sign ? 12 : 14
          lineHeight: 1.15
          wrapMode: Text.WordWrap
        }
        // the sign to look for, the same as in the hall
        Row {
          visible: todo.sign
          x: 12; y: 31
          Rectangle {
            readonly property bool plain: root.signName === ""
            width: code.width + 18; height: 28
            color: plain ? root.signColor : "#EEEFEC"
            border { width: plain ? 0 : 1; color: root.signColor }
            Strong { id: code; anchors.centerIn: parent; text: root.signCode; font.pixelSize: 16; color: parent.plain ? root.ink : root.signColor }
          }
          Rectangle {
            visible: root.signName !== ""
            width: place.width + 24; height: 28
            color: root.signColor
            Strong { id: place; anchors.centerIn: parent; text: root.signName; font.pixelSize: 15; color: "#EEEFEC" }
          }
        }
      }
      Line { visible: numbers.count > 0 }
      Row {
        visible: numbers.count > 0
        width: parent.width; height: 46
        Repeater {
          model: numbers
          delegate: Item {
            width: slip.width / 4; height: 46
            Rectangle { visible: index > 0; width: 1; height: parent.height; color: root.ink }
            Words { x: 9; y: 6; text: head; font.pixelSize: 11 }
            Strong { x: 9; y: 20; text: count; font.pixelSize: count.length > 5 ? 14 : 16 }
          }
        }
      }
      Line {}
      Item {  // 100 % means: one second in the warehouse takes one real second
        width: parent.width; height: 24
        Words {
          x: 12; anchors.verticalCenter: parent.verticalCenter
          text: root.speed < 0 ? "Starting" : "Runs at " + root.speed + " % of real time"
          font.pixelSize: 11
        }
      }
    }
    Rectangle { anchors.fill: parent; color: "transparent"; border { color: root.ink; width: 1 } }
  }

  // ---- the keys. H hides them
  Slip {
    visible: root.shown === 0 && root.there && root.box === null
    x: 14; anchors { top: slip.bottom; topMargin: 8 }
    width: slip.width
    height: list.height + 12
    Column {
      id: list
      y: 6
      width: parent.width
      Repeater {
        model: ListModel {
          ListElement { keys: "Up  Down"; what: "forward, back" }
          ListElement { keys: "Left  Right"; what: "turn" }
          ListElement { keys: "Q  E"; what: "slide left, right" }
          ListElement { keys: "+  -"; what: "speed" }
          ListElement { keys: "I J K L"; what: "turn the robot's camera" }
          ListElement { keys: "C"; what: "camera picture: size" }
          ListElement { keys: "1 2 3 4"; what: "free, follow, eyes, top" }
          ListElement { keys: "Mouse"; what: "drag, wheel: move view" }
          ListElement { keys: "R  N"; what: "again, next mission" }
          ListElement { keys: "M  H"; what: "sound, hide this" }
          ListElement { keys: "X"; what: "close everything" }
        }
        delegate: Item {
          width: list.width; height: 19
          Strong { x: 12; anchors.verticalCenter: parent.verticalCenter; text: keys; font.pixelSize: 12 }
          Words { x: 92; anchors.verticalCenter: parent.verticalCenter; text: what === "speed" && root.drive !== "" ? "speed: " + root.drive + " m/s" : what; font.pixelSize: 12 }
        }
      }
    }
  }

  // ---- the box you clicked on: its label, as it is printed on the cardboard
  Slip {
    id: label
    readonly property var box: root.box
    readonly property var colors: ({ A: "#AC4238", B: "#CEA034", C: "#3A6298" })
    visible: root.shown < 2 && box !== null
    x: 14; anchors { top: slip.bottom; topMargin: 8 }
    width: slip.width
    height: 166 + more.height

    Rectangle {
      x: 14; y: 18; width: 128; height: 128
      color: label.box && label.box.bits ? "#000000" : root.paper
      Grid {
        columns: 8
        Repeater {
          model: label.box && label.box.bits ? 64 : 0
          Rectangle { width: 16; height: 16; color: label.box.bits[index] === "1" ? root.paper : "#000000" }
        }
      }
      Words { visible: !(label.box && label.box.bits); anchors.centerIn: parent; text: "no label" }
    }
    Strong { x: 154; y: 16; text: label.box ? label.box.name : ""; font.pixelSize: 16 }
    Rectangle {
      x: 154; y: 48; width: 38; height: 38
      color: label.box ? label.colors[label.box.group] || root.ink : root.ink
      Strong { anchors.centerIn: parent; text: label.box ? label.box.group : ""; color: root.paper; font.pixelSize: 25 }
    }
    Strong { x: 203; y: 45; text: label.box ? label.box.size : ""; font.pixelSize: 36 }
    Strong { x: 154; y: 101; text: label.box ? label.box.lines[0] : ""; font.pixelSize: 12 }
    Strong { x: 154; y: 124; text: label.box ? label.box.lines[1] : ""; font.pixelSize: 16 }
    Line { y: 165 }
    Column {
      id: more
      y: 172
      width: parent.width
      bottomPadding: 12
      Repeater {
        model: label.box ? label.box.rows : []
        delegate: Item {
          width: more.width; height: 19
          Words { x: 14; anchors.verticalCenter: parent.verticalCenter; text: modelData[0]; font.pixelSize: 12 }
          Strong { x: 112; anchors.verticalCenter: parent.verticalCenter; text: modelData[1]; font.pixelSize: 12 }
        }
      }
    }
  }

  // ---- short messages: "2 of 3", "Bump: shelf. +5 seconds"
  Slip {
    id: note
    function show(text, time) { said.text = text; clear.interval = time; there = true; clear.restart() }
    property bool there: false
    visible: root.shown < 2 && there
    x: 274; y: 14
    width: said.width + 28
    height: 41
    color: said.text.indexOf("Bump") === 0 ? "#F2BE2E" : root.paper
    Strong { id: said; anchors.centerIn: parent; font.pixelSize: 14 }
    Timer { id: clear; onTriggered: note.there = false }
  }
}
