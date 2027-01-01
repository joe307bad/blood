// An application under test, for what a video shows: a window behind all others, in the colour that a file names. usage: light FILE
import AppKit

let file = CommandLine.arguments[1]
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let w = NSWindow(contentRect: NSRect(x: 80, y: 80, width: 640, height: 400), styleMask: [.titled], backing: .buffered, defer: false)
w.title = "The Light"
let says = NSTextField(labelWithString: "")
says.font = .boldSystemFont(ofSize: 72)
says.frame = NSRect(x: 40, y: 150, width: 560, height: 100)
let back = NSView()
back.wantsLayer = true
back.addSubview(says)
w.contentView = back
func look() {
    let word = ((try? String(contentsOfFile: file, encoding: .utf8)) ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
    let name = word.isEmpty ? "off" : word
    if says.stringValue == name { return }
    says.stringValue = name
    back.layer?.backgroundColor = (["green": NSColor.green, "red": .red][name] ?? .gray).cgColor
}
look()
Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { _ in look() }
w.orderBack(nil)
app.run()
