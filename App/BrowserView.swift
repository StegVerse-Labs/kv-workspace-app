import SwiftUI
import WebKit

// MARK: - StegBrowser
//
// The native browser: an app within the deck, like the others. Its
// open pages are its working set - a new page or a second page opens
// from inside the app, never by leaving and coming back.

struct BrowserView: View {
    @State private var pages: [String] = ["https://stegverse.org"]
    @State private var current = 0
    @State private var address = "https://stegverse.org"

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                TextField("Address", text: $address)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .textFieldStyle(.roundedBorder)
                    .onSubmit { go() }
                Button("Go") { go() }
            }
            .padding(8)
            WebView(urlString: pages[current])
            HStack {
                ForEach(Array(pages.enumerated()), id: \.offset) {
                    idx, _ in
                    Button("Page \(idx + 1)") { select(idx) }
                        .buttonStyle(.bordered)
                        .tint(idx == current ? .accentColor : .gray)
                }
                Button {
                    pages.append("https://stegverse.org")
                    select(pages.count - 1)
                } label: {
                    Image(systemName: "plus")
                }
                .buttonStyle(.bordered)
                if pages.count > 1 {
                    Button(role: .destructive) {
                        pages.remove(at: current)
                        select(max(0, current - 1))
                    } label: {
                        Image(systemName: "xmark")
                    }
                    .buttonStyle(.bordered)
                }
            }
            .padding(8)
        }
    }

    private func select(_ idx: Int) {
        current = idx
        address = pages[idx]
    }

    private func go() {
        var a = address.trimmingCharacters(in: .whitespaces)
        if !a.hasPrefix("http") { a = "https://" + a }
        pages[current] = a
        address = a
    }
}

struct WebView: UIViewRepresentable {
    let urlString: String

    func makeUIView(context: Context) -> WKWebView {
        let w = WKWebView()
        if let u = URL(string: urlString) {
            w.load(URLRequest(url: u))
        }
        return w
    }

    func updateUIView(_ w: WKWebView, context: Context) {
        if w.url?.absoluteString != urlString,
           let u = URL(string: urlString) {
            w.load(URLRequest(url: u))
        }
    }
}
