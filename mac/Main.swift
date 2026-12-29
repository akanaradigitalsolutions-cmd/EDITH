import AppKit
import WebKit


@main
@MainActor
final class Edith: NSObject, NSApplicationDelegate, NSWindowDelegate, WKUIDelegate, WKNavigationDelegate, WKDownloadDelegate, WKScriptMessageHandler {
    static func main() {
        let app = NSApplication.shared
        let delegate = Edith()
        app.delegate = delegate
        app.setActivationPolicy(.regular)
        withExtendedLifetime(delegate) { app.run() }
    }
    let child = Process()
    let output = Pipe()
    let lifetime = Pipe()
    var port: Int?
    var web: WKWebView!
    var window: NSWindow!
    var item: NSStatusItem!
    let control=MacControl()
    var learningActive=false
    @objc func cancelDesktop(){control.cancel()}
    let learning=Learning()
    @objc func stopLearning(){learning.stop()}
    func userContentController(_ controller:WKUserContentController, didReceive message:WKScriptMessage) {
        let origin=message.frameInfo.securityOrigin
        guard message.frameInfo.isMainFrame, origin.host=="127.0.0.1", origin.port==port else {return}
        if message.name=="desktop",let body=message.body as? [String:String],let mode=body["mode"] {
            if mode=="cancel" {control.cancel();return}
            guard window.isKeyWindow,!learningActive,!control.busy else {return}
            if mode=="calculator8" {control.testCalculator();return}
            if mode=="settings" {
                NSWorkspace.shared.open(URL(string:"x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")!)
                return
            }
            guard ["press","fill"].contains(mode),let text=body["text"],
                  let scope=body["scope"],["live","practice"].contains(scope) else {return}
            control.start(text:mode=="fill" ? text:nil,demo:scope=="practice")
            return
        }
        guard !control.busy,let action=message.body as? String else {return}
        if action=="start" && window.isKeyWindow {learning.choose()}
        if action=="stop" {learning.stop()}
    }
    var quitting = false

    func applicationDidFinishLaunching(_ note: Notification) {
        let config = WKWebViewConfiguration()
        config.userContentController.add(self,name:"learning")
        config.userContentController.add(self,name:"desktop")
        control.report = { [weak self] message,busy in
            guard let self else {return}
            self.item.button?.title=busy ? "EDITH · "+(message.split(separator:"·").last.map(String.init) ?? "Review") : "EDITH"
            self.web.callAsyncJavaScript("desktopStatus(message,busy)",arguments:["message":message,"busy":busy],in:nil,in:.page,completionHandler:nil)
        }
        learning.update = { [weak self] state, labels in
            guard let self else {return}
            self.learningActive=["watching","choosing"].contains(state)
            self.item.button?.title = state=="watching" ? "● EDITH LEARNING" : "EDITH"
            self.web.callAsyncJavaScript("learningUpdate(state,labels)",arguments:["state":state,"labels":labels],in:nil,in:.page,completionHandler:nil)
        }
        config.websiteDataStore = .nonPersistent()
        config.mediaTypesRequiringUserActionForPlayback = []
        web = WKWebView(frame: .zero, configuration: config)
        web.uiDelegate = self
        web.navigationDelegate = self
        web.underPageBackgroundColor = NSColor(red:0.02,green:0.05,blue:0.09,alpha:1)
        window = NSWindow(contentRect:NSRect(x:0,y:0,width:1150,height:790),
                          styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title = "EDITH 0.9.1 • Starting"
        window.minSize = NSSize(width:560,height:520)
        window.center()
        window.isReleasedWhenClosed = false
        window.delegate = self
        window.contentView = web
        window.appearance = NSAppearance(named:.darkAqua)
        makeMenus()
        for event in [NSWorkspace.willSleepNotification,NSWorkspace.sessionDidResignActiveNotification] {
            NSWorkspace.shared.notificationCenter.addObserver(self,selector:#selector(sessionPaused(_:)),name:event,object:nil)
        }
        show()
        guard let root = Bundle.main.object(forInfoDictionaryKey:"EdithRoot") as? String else { fail();return }
        child.currentDirectoryURL = URL(fileURLWithPath:root)
        child.executableURL = URL(fileURLWithPath:root+"/.venv-voice/bin/python")
        child.arguments = ["-B",root+"/edith.py","--native"]
        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        child.environment = env
        child.standardOutput = output
        child.standardInput = lifetime
        child.terminationHandler = { [weak self] _ in DispatchQueue.main.async { [weak self] in self?.fail() } }
        do { try child.run() } catch {fail();return}
        let handle = output.fileHandleForReading
        DispatchQueue.global().async { [weak self] in
            let bytes = handle.availableData
            DispatchQueue.main.async { [weak self] in
                guard let self, let address = String(data:bytes,encoding:.utf8)?.trimmingCharacters(in:.whitespacesAndNewlines),
                      let url=URL(string:address),url.scheme=="http",url.host=="127.0.0.1",let p=url.port,
                      url.fragment != nil else {self?.fail();return}
                self.port=p
                self.web.load(URLRequest(url:url))
            }
        }
    }
    func fail() {
        if quitting {return}
        quitting=true
        if CommandLine.arguments.contains("--smoke-test") {exit(1)}
        let alert=NSAlert()
        alert.messageText="EDITH's local service stopped"
        alert.informativeText="Check the checkout and .venv-voice folder. Rebuild the app if the project moved."
        alert.runModal()
        NSApp.terminate(nil)
    }
    func commands() -> NSMenu {
        let m=NSMenu()
        for (title,action,key) in [("Show EDITH",#selector(show),"1"),("Cancel desktop action",#selector(cancelDesktop),""),("Stop learning",#selector(stopLearning),""),("Microphone settings",#selector(permissions),""),
                                   ("Stop and quit EDITH",#selector(stop),"q")] {
            m.addItem(withTitle:title,action:action,keyEquivalent:key).target=self
        }
        return m
    }
    func makeMenus() {
        let main=NSMenu()
        let app=NSMenuItem()
        main.addItem(app)
        app.submenu=commands()
        let edit=NSMenuItem()
        main.addItem(edit)
        edit.submenu=NSMenu(title:"Edit")
        for (title,key) in [("Undo","z"),("Cut","x"),("Copy","c"),("Paste","v"),("Select All","a")] {
            edit.submenu?.addItem(withTitle:title,action:Selector(title=="Select All" ? "selectAll:" : title.lowercased()+":"),keyEquivalent:key)
        }
        NSApp.mainMenu=main
        item=NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        item.button?.title="EDITH"
        item.menu=commands()
    }
    @objc func sessionPaused(_ notification:Notification) {
        control.cancel()
        learning.stop()
    }
    @objc func show(){window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps:true)}
    @objc func permissions(){NSWorkspace.shared.open(URL(string:"x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone")!)}
    @objc func stop(){ NSApp.terminate(nil) }
    func applicationShouldHandleReopen(_ sender:NSApplication,hasVisibleWindows flag:Bool)->Bool {show();return true}
    func windowShouldClose(_ sender:NSWindow)->Bool {
        if control.busy {control.cancel()}
        learning.stop()
        web.evaluateJavaScript("stopAudio()")
        web.setMicrophoneCaptureState(.none)
        sender.orderOut(nil)
        return false
    }
    func applicationWillTerminate(_ notification:Notification) {
        quitting=true
        if control.busy {control.cancel()}
        learning.stop()
        lifetime.fileHandleForWriting.closeFile()
        if child.isRunning {child.terminate()}
    }
    func webView(_ view:WKWebView, didFinish navigation:WKNavigation!) {
        if control.busy {control.cancel()}
        learning.stop()
        window.title="EDITH 0.9.1 • Command deck"
        if CommandLine.arguments.contains("--smoke-test") {
            guard control.testPractice() else {exit(4)}
            guard Workflow.labels("Google Ads budget private@example.org") == ["Google Ads","Check budget"] else {exit(3)}
            DispatchQueue.main.asyncAfter(deadline:.now()+3) {
                view.callAsyncJavaScript("""
                if (!$('#health').textContent.includes('Local vault') ||
                    !$('#actionChoice').options.length || typeof MediaRecorder === 'undefined' ||
                    !navigator.mediaDevices?.getUserMedia) return "startup";
                if ($('#desktop').hidden || $('#scope09').value!=='practice') return 'control';
                if (!$('#calc09').hidden) return 'practice visibility';
                scope09.value='live';scope09.onchange();
                if ($('#calc09').hidden || !$('#calc09').onclick) return 'calculator test';
                desktopStatus('Checking',true);
                if (!$('#calc09').disabled) return 'busy state';
                desktopStatus('Ready',false);
                if (!$('#calc09').hidden) return 'practice reset';
                if ($('#learn').hidden) return "bridge";
                $('#taskName').value='Sample';
                learningUpdate('watching',['Check budget']);
                learningUpdate('watching',['Check budget']);
                learningUpdate('stopped',[]);
                if ($('#reviewSkill').hidden || steps.length!==1 || !draft.value.includes('Check budget')) return "draft";
                $('#dropSkill').click();
                if (draft.value || !$('#reviewSkill').hidden) return "discard";
                const notesBefore=memories;
                const callBefore=localCall;
                memories=[{group:'Skills',name:'Test',text:'Review rates'}];
                refreshProcedures();
                sourceList.querySelector('input').click();
                if(!$('#model').value) $('#model').add(new Option('Test','Test'));
                localCall=async payload=>({sources:payload.sources,answer:'Review property'});
                await $('#interpret').onclick();
                if ($('#procedureReview').hidden || !formattedProcedure().includes('Skills/Test') ||
                    !formattedProcedure().includes('Review property')) return 'procedure';
                $('#discardProcedure').click();
                if (procedureBody.value || !$('#procedureReview').hidden) return 'discard procedure';
                localCall=callBefore;
                memories=notesBefore;
                refreshProcedures();
                await profilesPanel();
                if (!$('#profileStatus').textContent.includes('profiles found')) return "profiles";
                const profile=catalog.profiles[0];
                await openCommand('Open Google Ads'+(profile?' in Chrome profile '+profile:''));
                const ready=$('#actionDialog').open && $('#actionDetail').textContent.includes('ads.google.com')
                    && (!profile || $('#actionDetail').textContent.includes(profile));
                await decide(false);
                return ready && !$('#actionDialog').open && $('#actionStatus').textContent==='Cancelled.';
                """,arguments:[:],in:nil,in:.page) { result in
                    guard case .success(let ok) = result, ok as? Bool == true else {print(result);exit(2)}
                    print("Practice controls, approval checks, native vault, procedure draft, learning draft, discard, profiles, preview and cancellation passed")
                    NSApp.terminate(nil)
                }
            }
        }
    }
    func webView(_ view:WKWebView, decidePolicyFor action:WKNavigationAction,decisionHandler:@escaping(WKNavigationActionPolicy)->Void){
        guard let url=action.request.url,let p=port else {decisionHandler(.cancel);return}
        if action.shouldPerformDownload && url.absoluteString.hasPrefix("blob:http://127.0.0.1:\(p)/") {decisionHandler(.download);return}
        decisionHandler(url.scheme=="http" && url.host=="127.0.0.1" && url.port==p && url.path=="/" ? .allow:.cancel)
    }
    func webView(_ webView:WKWebView,navigationAction:WKNavigationAction,didBecome download:WKDownload){download.delegate=self}
    func download(_ download:WKDownload,decideDestinationUsing response:URLResponse,suggestedFilename:String,completionHandler:@escaping(URL?)->Void){
        let panel=NSSavePanel()
        panel.nameFieldStringValue="EDITH-Brain.zip"
        panel.beginSheetModal(for:window){choice in completionHandler(choice == .OK ? panel.url:nil)}
    }
    func webView(_ view: WKWebView,runOpenPanelWith parameters:WKOpenPanelParameters,initiatedByFrame frame:WKFrameInfo,completionHandler:@escaping ([URL]?)->Void){
        let panel=NSOpenPanel()
        panel.beginSheetModal(for:window){choice in completionHandler(choice == .OK ? panel.urls:nil)}
    }
    func webView(_ view:WKWebView,runJavaScriptConfirmPanelWithMessage message:String,initiatedByFrame frame:WKFrameInfo,completionHandler:@escaping(Bool)->Void){
        let alert=NSAlert()
        alert.messageText=message
        alert.addButton(withTitle:"Continue")
        alert.addButton(withTitle:"Cancel")
        alert.beginSheetModal(for:window){choice in completionHandler(choice == .alertFirstButtonReturn)}
    }
    func webView(_ view:WKWebView,requestMediaCapturePermissionFor origin:WKSecurityOrigin,initiatedByFrame frame:WKFrameInfo,type:WKMediaCaptureType,decisionHandler:@escaping(WKPermissionDecision)->Void){
        guard frame.isMainFrame,origin.host=="127.0.0.1",origin.port==port,type == .microphone,window.isVisible else {decisionHandler(.deny);return}
        decisionHandler(.prompt)
    }
}
