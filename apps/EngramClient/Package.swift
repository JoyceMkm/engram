// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "EngramClient",
    platforms: [
        .iOS(.v18),
        .macOS(.v15),
    ],
    products: [
        .library(
            name: "EngramClient",
            targets: ["EngramClient"]
        ),
    ],
    targets: [
        .target(
            name: "EngramClient"
        ),
    ]
)
