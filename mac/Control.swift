import AppKit
import ApplicationServices

struct DesktopStep {
    let text: String?
    let app: String
    let window: String
    let label: String
    let perform: () -> Bool

    static func valid(_ text:String?) -> Bool {
        guard let text else {return true}
        return text.utf16.count <= 240 && !text.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty &&
            !text.unicodeScalars.contains { CharacterSet.controlCharacters.contains($0) || CharacterSet.newlines.contains($0) }
    }
}

// Every decision consumes the preview, including a failed revalidation.
struct Approval {
    private var pending: (UUID,TimeInterval,DesktopStep)?
    mutating func stage(_ step:DesktopStep, now:TimeInterval) -> UUID {
        let id=UUID()
        pending=(id,now+30,step)
        return id
    }
    mutating func cancel(){ pending=nil }
    mutating func take(_ id:UUID, now:TimeInterval) -> DesktopStep? {
        guard let (key,end,step)=pending, key==id else {return nil}
        pending=nil
        return now<end && DesktopStep.valid(step.text) ? step : nil
    }
}

private func attribute(_ element:AXUIElement,_ key:String) -> CFTypeRef? {
    var value:CFTypeRef?
    guard AXUIElementCopyAttributeValue(element,key as CFString,&value) == .success else {return nil}
    return value
}

private final class ReviewPanel:NSPanel {
    override var canBecomeKey:Bool {false}
    override var canBecomeMain:Bool {false}
}

private struct Target {
    let element:AXUIElement
    let window:AXUIElement
    let title:String
    let label:String
    let role:String
    let pid:pid_t

    static func read(_ point:CGPoint, typing:Bool) -> Target? {
        var hit:AXUIElement?
        let system=AXUIElementCreateSystemWide()
        AXUIElementSetMessagingTimeout(system,0.6)
        guard AXUIElementCopyElementAtPosition(system,Float(point.x),Float(point.y),&hit) == .success,
              let node=hit else {return nil}
        AXUIElementSetMessagingTimeout(node,0.6)
        var pid:pid_t=0
        guard AXUIElementGetPid(node,&pid) == .success, pid != getpid(),
              NSWorkspace.shared.frontmostApplication?.processIdentifier==pid,
              let role=attribute(node,kAXRoleAttribute) as? String,
              attribute(node,kAXEnabledAttribute) as? Bool == true,
              let w=attribute(node,kAXWindowAttribute),CFGetTypeID(w)==AXUIElementGetTypeID(),
              let front=attribute(AXUIElementCreateApplication(pid),kAXFocusedWindowAttribute),
              CFEqual(w,front) else {return nil}
        let window=w as! AXUIElement
        guard let title=attribute(window,kAXTitleAttribute) as? String,!title.isEmpty else {return nil}
        if typing {
            var writable:DarwinBoolean=false
            guard role==kAXTextFieldRole || role==kAXTextAreaRole,
                  attribute(node,kAXSubroleAttribute) as? String != kAXSecureTextFieldSubrole,
                  attribute(node,kAXValueAttribute) as? String == "",
                  AXUIElementIsAttributeSettable(node,kAXValueAttribute as CFString,&writable) == .success,
                  writable.boolValue else {return nil}
        } else {
            var actions:CFArray?
            guard role==kAXButtonRole || role=="AXLink",
                  AXUIElementCopyActionNames(node,&actions) == .success,
                  (actions as? [String])?.contains(kAXPressAction)==true else {return nil}
        }
        let names=[kAXTitleAttribute,kAXDescriptionAttribute,kAXPlaceholderValueAttribute]
        guard let label=names.compactMap({attribute(node,$0) as? String}).first(where:{!$0.isEmpty}),
              [label,title].allSatisfy({$0.count<=140 && DesktopStep.valid($0)}) else {return nil}
        return Target(element:node,window:window,title:title,label:label,role:role,pid:pid)
    }

    func step(at point:CGPoint,text:String?) -> DesktopStep {
        let name=NSRunningApplication(processIdentifier:pid)?.localizedName ?? "App"
        return DesktopStep(text:text,app:name,window:title,label:label) {
            guard AXIsProcessTrusted(),let check=Target.read(point,typing:text != nil),
                  pid==check.pid,role==check.role,title==check.title,label==check.label,
                  CFEqual(element,check.element),CFEqual(window,check.window) else {return false}
            if let text {
                return AXUIElementSetAttributeValue(element,kAXValueAttribute as CFString,text as CFString) == .success
                    && attribute(element,kAXValueAttribute) as? String == text
            }
            return AXUIElementPerformAction(element,kAXPressAction as CFString) == .success
        }
    }
}

@MainActor
final class MacControl: NSObject {
    var report:(String,Bool)->Void={_,_ in}
    private var timer:Timer?
    private var panel:NSPanel?
    private var practice:NSWindow?
    private var gate=Approval()
    private var active:UUID?
    private var sampling=false
    private var now:TimeInterval {ProcessInfo.processInfo.systemUptime}
    var busy:Bool {sampling || active != nil}

    @objc func cancel(){if busy {finish("Cancelled. No action sent.")}}
    private func finish(_ message:String) {
        gate.cancel()
        active=nil
        sampling=false
        timer?.invalidate()
        panel?.orderOut(nil)
        panel=nil
        report(message,false)
    }

    func start(text:String?,demo:Bool) {
        guard !busy else {return}
        guard DesktopStep.valid(text) else {finish("Enter one line of plain text, up to 240 characters.");return}
        if demo {rehearse(text);return}
        guard AXIsProcessTrusted() else {
            finish("Enable EDITH in Accessibility settings, then try again.")
            return
        }
        sampling=true
        let deadline=now+7
        report("Switch to the target window and hover · 7s",true)
        timer=Timer.scheduledTimer(withTimeInterval:1,repeats:true){[weak self] timer in
            MainActor.assumeIsolated {
                guard let self,self.sampling else {timer.invalidate();return}
                let seconds=Int(ceil(deadline-self.now))
                if seconds < -1 {self.cancel();return}
                if seconds>0 {self.report("Hover over the control · \(seconds)s",true);return}
                timer.invalidate()
                guard let point=CGEvent(source:nil)?.location,
                      let target=Target.read(point,typing:text != nil) else {
                    self.finish("No supported target. Try a labelled button, link or empty editable field in the front window.")
                    return
                }
                self.preview(target.step(at:point,text:text))
            }
        }
    }

    private func preview(_ step:DesktopStep) {
        sampling=false
        let id=gate.stage(step,now:now)
        active=id
        let p=ReviewPanel(contentRect:NSRect(x:0,y:0,width:420,height:300),
                      styleMask:[.titled,.nonactivatingPanel],backing:.buffered,defer:false)
        p.title="EDITH · Review once · 30 seconds"
        p.level = .floating
        p.isFloatingPanel=true
        p.hidesOnDeactivate=false
        p.collectionBehavior=[.canJoinAllSpaces,.fullScreenAuxiliary]
        p.appearance=NSAppearance(named:.darkAqua)
        p.isReleasedWhenClosed=false
        let action=step.text.map{"Fill empty field “\(step.label)” with\n\($0)"} ?? "Press “\(step.label)”"
        let info=NSTextField(wrappingLabelWithString:"\(step.app)\n\(step.window)\n\n\(action)\n\nVerify the account. This may change live data.")
        info.frame=NSRect(x:18,y:62,width:384,height:222)
        info.font=NSFont.systemFont(ofSize:14)
        guard info.cell!.cellSize(forBounds: NSRect(x:0,y:0,width:384,height:2000)).height<=222 else {
            finish("Preview too long. Use a shorter value or window title.");return
        }
        p.contentView?.addSubview(info)
        let no=NSButton(title:"Cancel",target:self,action:#selector(cancel))
        no.frame=NSRect(x:16,y:14,width:110,height:34)
        let yes=NSButton(title:"Approve once",target:self,action:#selector(approve(_:)))
        yes.identifier=NSUserInterfaceItemIdentifier(id.uuidString)
        yes.frame=NSRect(x:250,y:14,width:150,height:34)
        p.contentView?.addSubview(no)
        p.contentView?.addSubview(yes)
        let mouse=NSEvent.mouseLocation
        if let screen=NSScreen.screens.first(where:{$0.frame.contains(mouse)}) {
            let f=screen.visibleFrame
            p.setFrameOrigin(NSPoint(x:mouse.x<f.midX ? f.maxX-440:f.minX+20,y:f.maxY-365))
        }
        panel=p
        p.orderFrontRegardless()
        report("Check the floating preview · 30s",true)
        timer=Timer.scheduledTimer(withTimeInterval:30,repeats:false){[weak self] _ in
            MainActor.assumeIsolated {if self?.active==id {self?.finish("Preview expired.")}}
        }
    }

    @objc private func approve(_ button:NSButton) {
        guard let id=active,button.identifier?.rawValue==id.uuidString else {return}
        guard let step=gate.take(id,now:now) else {finish("Preview expired.");return}
        button.isEnabled=false
        panel?.orderOut(nil)
        let success=step.perform()
        finish(success ? "Action accepted. Verify the result in the target window." :
            "Target changed or action unconfirmed. Check the window before retrying.")
    }

    @objc private func samplePressed(_ sender:NSButton){sender.title="Review complete"}
    private func rehearse(_ text:String?) {
        practice?.orderOut(nil)
        let w=NSWindow(contentRect:NSRect(x:0,y:0,width:380,height:125),styleMask:[.titled,.closable],backing:.buffered,defer:false)
        w.isReleasedWhenClosed=false
        w.title="Practice · Campaign review"
        let field=NSTextField()
        field.placeholderString="Campaign name"
        field.frame=NSRect(x:20,y:75,width:340,height:26)
        let button=NSButton(title:"Review campaign",target:self,action:#selector(samplePressed(_:)))
        button.frame=NSRect(x:20,y:20,width:190,height:34)
        w.contentView?.addSubview(field)
        w.contentView?.addSubview(button)
        practice=w
        w.center()
        w.makeKeyAndOrderFront(nil)
        preview(DesktopStep(text:text,app:"EDITH practice",window:w.title,label:text==nil ? button.title:"Campaign name"){
            guard w.isVisible,field.stringValue.isEmpty,button.title=="Review campaign" else {return false}
            if let text {field.stringValue=text;return field.stringValue==text}
            button.performClick(nil)
            return button.title=="Review complete"
        })
    }

    func testPractice() -> Bool {
        defer {practice?.orderOut(nil);cancel()}
        guard !DesktopStep.valid(""), !DesktopStep.valid("one\ntwo"),
              !DesktopStep.valid(String(repeating:"x",count:241)) else {return false}
        let sample=DesktopStep(text:nil,app:"Test",window:"Window",label:"Test"){true}
        var test=Approval()
        let expired=test.stage(sample,now:0)
        guard test.take(expired,now:30)==nil else {return false}
        let cancelled=test.stage(sample,now:31)
        test.cancel()
        guard test.take(cancelled,now:32)==nil else {return false}
        let valid=test.stage(sample,now:31)
        guard test.take(expired,now:32)==nil,test.take(valid,now:32) != nil,
              test.take(valid,now:33)==nil else {return false}
        for text:String? in [nil,"Test campaign"] {
            rehearse(text)
            guard let controls=practice?.contentView?.subviews,
                  let field=controls.first as? NSTextField,let button=controls.last as? NSButton,
                  let approveButton=panel?.contentView?.subviews.last as? NSButton else {return false}
            approve(approveButton)
            guard !busy,field.stringValue==(text ?? ""),
                  button.title==(text==nil ? "Review complete":"Review campaign") else {return false}
        }
        rehearse("Test")
        guard let field=practice?.contentView?.subviews.first as? NSTextField,
              let approveButton=panel?.contentView?.subviews.last as? NSButton else {return false}
        field.stringValue="Changed"
        approve(approveButton)
        return field.stringValue=="Changed" && !busy
    }
}
