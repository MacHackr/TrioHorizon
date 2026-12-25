// Linux only. The pinned helpers import CoreGraphics for CGRect and CGFloat.
// Compile as a private compatibility module only for the synthetic replay.
@_exported import Foundation

public extension String {
    init(localized key: String, comment: String = "") {
        self = NSLocalizedString(key, comment: comment)
    }
}
