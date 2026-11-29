#!/usr/bin/env python3
"""Generate XcodeGen project.yml and a minimal .xcodeproj for a Swift tree.

Never edits the user's source files. Optional App wrappers and all project
files are written under the output directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

MAIN_RE = re.compile(r"^\s*@main\b", re.M)
VIEW_RE = re.compile(r"\bstruct\s+(\w+)\s*:\s*View\b")
APP_RE = re.compile(r"\bstruct\s+(\w+)\s*:\s*App\b")
PREVIEW_RE = re.compile(r"#Preview[^\n]*\n\s*(\w+)\s*\(", re.M)
DECL_RE = re.compile(r"\b(?:struct|class|enum|actor|protocol|typealias)\s+(\w+)")
CONSTRUCT_RE = re.compile(r"(?<![\w.])([A-Z][A-Za-z0-9_]*)\s*\(")
CAMERA_RE = re.compile(
    r"\b(AVFoundation|AVCapture|AVCaptureSession|UIImagePickerController|"
    r"NSCameraUsageDescription|ARKit|ARSession|PHPicker|PhotosUI)\b"
)

SWIFT_STD_OR_APPLE = {
    "Alignment", "AnyView", "Array", "Binding", "Bool", "Bundle", "Button",
    "CGFloat", "CGPoint", "CGRect", "CGSize", "Capsule", "Circle", "Color",
    "ContentView", "Data", "Date", "Decoder", "Dictionary", "Divider",
    "Double", "EmptyView", "Encoder", "Entity", "Error", "Float", "ForEach",
    "Foundation", "GeometryProxy", "GeometryReader", "Group", "HStack",
    "Image", "Int", "Label", "LazyHStack", "LazyVStack", "List", "ModelEntity",
    "NavigationStack", "NavigationSplitView", "NavigationView", "Notification",
    "ObservableObject", "Optional", "Path", "Preview", "ProgressView",
    "Published", "Rectangle", "RealityView", "RoundedRectangle", "Scene",
    "ScrollView", "Section", "Set", "Shape", "Slider", "Spacer", "State",
    "StateObject", "String", "Task", "Text", "TextField", "Toggle", "URL",
    "UUID", "VStack", "View", "WindowGroup", "ZStack", "SIMD2", "SIMD3",
    "SIMD4", "WorldAnchor", "AnchorEntity", "DateFormatter", "FileManager",
    "JSONDecoder", "JSONEncoder", "Timer", "URLSession", "UserDefaults",
    "Locale", "Calendar", "TimeZone", "Result", "Range", "ClosedRange",
    "Never", "CommandGroup", "Menu", "TabView", "Form", "Picker", "Stepper",
    "SecureField", "TextEditor", "Alert", "ColorPicker", "DatePicker",
    "Gauge", "Grid", "GridRow", "LazyVGrid", "LazyHGrid", "Canvas", "Chart",
    "App", "ScenePhase", "Environment", "EnvironmentObject", "ObservedObject",
    "Animation", "Transaction", "UnitPoint", "Angle", "LinearGradient",
    "Material", "Font", "ShareLink", "Link", "DisclosureGroup", "TimelineView",
    "PreviewProvider", "UIApplication", "UIView", "NSObject", "NSError",
    "Decodable", "Encodable", "Hashable", "Identifiable", "Codable",
    "CaseIterable", "Equatable", "Comparable", "ID", "Self", "Type",
    "ContentUnavailableView", "GroupBox", "ControlGroup", "ViewThatFits",
    "AnyShape", "ContainerRelativeShape", "UnevenRoundedRectangle",
}


def xid(tag: str) -> str:
    return hashlib.sha1(tag.encode("utf-8")).hexdigest().upper()[:24]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def iter_apple_files(root: Path) -> list[Path]:
    skip = {".git", ".oro-build", "DerivedData", "build", ".build",
            "node_modules", ".swiftpm", "xcuserdata"}
    files: list[Path] = []
    asset_dirs: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in skip
            and not d.endswith((".xcodeproj", ".xcworkspace", ".xcassets", ".rkassets"))
        ]
        p = Path(dirpath)
        for d in os.listdir(dirpath):
            dp = p / d
            if dp.is_dir() and d.endswith((".xcassets", ".rkassets")):
                asset_dirs.append(dp)
        for fn in filenames:
            fp = p / fn
            if fp.suffix in {".swift", ".metal", ".intentdefinition", ".xcstrings"}:
                files.append(fp)
    return sorted(files) + sorted(asset_dirs)


def analyze(swift_files: list[Path]) -> dict:
    mains, apps, views, previews = [], [], [], []
    declared, constructed, imports = set(), set(), set()
    uses_camera = uses_arkit = uses_realitykit = False
    for path in swift_files:
        if path.suffix != ".swift":
            continue
        text = read_text(path)
        if MAIN_RE.search(text):
            mains.append(str(path))
        apps += APP_RE.findall(text)
        views += VIEW_RE.findall(text)
        previews += PREVIEW_RE.findall(text)
        declared.update(DECL_RE.findall(text))
        constructed.update(CONSTRUCT_RE.findall(text))
        if CAMERA_RE.search(text):
            uses_camera = True
        if re.search(r"\bimport\s+ARKit\b", text):
            uses_arkit = True
        if re.search(r"\bimport\s+RealityKit\b", text):
            uses_realitykit = True
        imports.update(re.findall(r"^\s*import\s+(\w+)", text, re.M))
    missing = sorted(
        t for t in constructed
        if t not in declared and t not in SWIFT_STD_OR_APPLE
        and t not in views and t not in apps
        and not t.endswith("Error")
        and len(t) > 1
    )
    root_view = None
    if "ContentView" in views:
        root_view = "ContentView"
    else:
        for p in previews:
            if p in views:
                root_view = p
                break
        if root_view is None:
            for v in views:
                if v.endswith("View") and v not in {"AnyView", "EmptyView"}:
                    root_view = v
                    break
        if root_view is None and views:
            root_view = views[0]
    return {
        "has_main": bool(mains),
        "main_files": mains,
        "apps": apps,
        "views": views,
        "previews": previews,
        "declared": sorted(declared),
        "missing_types": missing,
        "root_view": root_view,
        "uses_camera": uses_camera,
        "uses_arkit": uses_arkit,
        "uses_realitykit": uses_realitykit,
        "imports": sorted(imports),
    }


def yaml_escape(s: str) -> str:
    special = set(':#{}[],&*?|-<>=!%@$()')
    special.update(['\\', chr(34), chr(39), chr(10), chr(9)])
    if s == '' or any(c in special for c in s) or s[0].isspace() or s[-1].isspace():
        return json.dumps(s)
    return s


def quote_setting(v: str) -> str:
    if v == "" or any(c in v for c in " \t$()\"'\\/*"):
        return json.dumps(v)
    return v


def platform_settings(platform: str, info: dict, team: str, bundle_id: str, display: str) -> dict:
    plat = platform.lower()
    target = {
        "PRODUCT_BUNDLE_IDENTIFIER": bundle_id,
        "PRODUCT_NAME": "$(TARGET_NAME)",
        "GENERATE_INFOPLIST_FILE": "YES",
        "INFOPLIST_KEY_CFBundleDisplayName": display,
        "INFOPLIST_KEY_LSApplicationCategoryType": "public.app-category.utilities",
        "CURRENT_PROJECT_VERSION": "1",
        "MARKETING_VERSION": "1.0",
        "SWIFT_VERSION": "5.0",
        "SWIFT_EMIT_LOC_STRINGS": "YES",
        "ENABLE_PREVIEWS": "YES",
        "CODE_SIGN_STYLE": "Automatic",
        "LD_RUNPATH_SEARCH_PATHS": "$(inherited) @executable_path/Frameworks",
        "ASSETCATALOG_COMPILER_GENERATE_SWIFT_ASSET_SYMBOL_EXTENSIONS": "YES",
    }
    if team:
        target["DEVELOPMENT_TEAM"] = team
    if plat in {"visionos", "vision", "xros"}:
        target["SDKROOT"] = "xros"
        target["SUPPORTED_PLATFORMS"] = "xros xrsimulator"
        target["SUPPORTS_MACCATALYST"] = "NO"
        target["TARGETED_DEVICE_FAMILY"] = "7"
        target["XROS_DEPLOYMENT_TARGET"] = os.environ.get("ORO_VISIONOS_VERSION", "2.0")
        target["INFOPLIST_KEY_UILaunchScreen_Generation"] = "YES"
        target["INFOPLIST_KEY_NSHandsTrackingUsageDescription"] = (
            "Used for pinch and spatial interaction in the app."
        )
        target["INFOPLIST_KEY_NSWorldSensingUsageDescription"] = (
            "Used to place content in your space."
        )
    elif plat in {"ios", "iphoneos"}:
        target["SDKROOT"] = "iphoneos"
        target["SUPPORTED_PLATFORMS"] = "iphoneos iphonesimulator"
        target["TARGETED_DEVICE_FAMILY"] = "1,2"
        target["IPHONEOS_DEPLOYMENT_TARGET"] = os.environ.get("ORO_IOS_VERSION", "17.0")
        target["INFOPLIST_KEY_UILaunchScreen_Generation"] = "YES"
    elif plat in {"macos", "mac", "macosx"}:
        target["SDKROOT"] = "macosx"
        target["SUPPORTED_PLATFORMS"] = "macosx"
        target["MACOSX_DEPLOYMENT_TARGET"] = os.environ.get("ORO_MACOS_VERSION", "14.0")
        target["COMBINE_HIDPI_IMAGES"] = "YES"
        target["INFOPLIST_KEY_NSHighResolutionCapable"] = "YES"
        target["LD_RUNPATH_SEARCH_PATHS"] = "$(inherited) @executable_path/../Frameworks"
    else:
        raise SystemExit(f"unknown platform: {platform}")
    if info.get("uses_camera"):
        target["INFOPLIST_KEY_NSCameraUsageDescription"] = (
            "This app uses the camera as declared in its source."
        )
    if "PrescriptionEstimate" in info.get("declared", []) or "AcuityTestView" in info.get("views", []):
        target["INFOPLIST_KEY_LSApplicationCategoryType"] = "public.app-category.healthcare"
    return target


def write_project_yml(out: Path, name: str, platform: str, sources_spec: list, settings: dict, bundle_id: str) -> None:
    plat_map = {
        "vision": "visionOS", "visionos": "visionOS", "xros": "visionOS",
        "ios": "iOS", "iphoneos": "iOS",
        "macos": "macOS", "mac": "macOS", "macosx": "macOS",
    }
    plat = plat_map[platform.lower()]
    dep = {
        "visionOS": os.environ.get("ORO_VISIONOS_VERSION", "2.0"),
        "iOS": os.environ.get("ORO_IOS_VERSION", "17.0"),
        "macOS": os.environ.get("ORO_MACOS_VERSION", "14.0"),
    }
    prefix = bundle_id.rsplit(".", 1)[0] if "." in bundle_id else bundle_id
    lines = [
        "# Generated by oro. Original Swift sources were not edited.",
        f"name: {yaml_escape(name)}",
        "options:",
        f"  bundleIdPrefix: {yaml_escape(prefix)}",
        "  createIntermediateGroups: true",
        "  deploymentTarget:",
        f"    {plat}: {json.dumps(dep[plat])}",
        "settings:",
        "  base:",
    ]
    skip = {"SDKROOT", "SUPPORTED_PLATFORMS", "TARGETED_DEVICE_FAMILY"}
    for k, v in settings.items():
        if k in skip:
            continue
        lines.append(f"    {k}: {yaml_escape(v)}")
    lines += [
        "targets:",
        f"  {yaml_escape(name)}:",
        "    type: application",
        f"    platform: {plat}",
        "    sources:",
    ]
    for src in sources_spec:
        lines.append(f"      - path: {yaml_escape(src['path'])}")
    lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")


def write_wrapper(path: Path, root_view: str | None) -> None:
    view = root_view or "OroGeneratedRootView"
    extra = ""
    if root_view is None:
        extra = """
struct OroGeneratedRootView: View {
    var body: some View {
        Text("oro: no SwiftUI View was auto-detected. Add a ContentView, or re-run with --root-view Name.")
            .padding()
    }
}
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""// Generated by oro. Added because no @main App was found.
// Original sources were not edited.
import SwiftUI

@main
struct OroGeneratedApp: App {{
    var body: some Scene {{
        WindowGroup {{
            {view}()
        }}
        #if os(visionOS)
        .windowStyle(.plain)
        #endif
    }}
}}
{extra}
""",
        encoding="utf-8",
    )


def pbx_file_type(path: Path) -> str:
    return {
        ".swift": "sourcecode.swift",
        ".metal": "sourcecode.metal",
        ".xcstrings": "text.json.xcstrings",
        ".intentdefinition": "sourcecode.intentdefinition",
        ".plist": "text.plist.xml",
    }.get(path.suffix, "text")

def write_xcodeproj(project_dir: Path, name: str, file_specs: list, settings: dict, platform: str) -> dict:
    """Write a minimal .xcodeproj, shared scheme, and workspace.

    file_specs: list of (realpath, display_path_relative_to_project_dir)
    """
    proj_path = project_dir / f"{name}.xcodeproj"
    proj_path.mkdir(parents=True, exist_ok=True)

    project_id = xid(f"{name}.project")
    target_id = xid(f"{name}.target")
    app_ref = xid(f"{name}.app")
    group_root = xid(f"{name}.group.root")
    group_prod = xid(f"{name}.group.products")
    phase_src = xid(f"{name}.phase.sources")
    phase_fw = xid(f"{name}.phase.frameworks")
    phase_res = xid(f"{name}.phase.resources")
    cfg_list_prj = xid(f"{name}.cfgs.project")
    cfg_list_tgt = xid(f"{name}.cfgs.target")
    cfg_prj_dbg = xid(f"{name}.cfg.project.debug")
    cfg_prj_rel = xid(f"{name}.cfg.project.release")
    cfg_tgt_dbg = xid(f"{name}.cfg.target.debug")
    cfg_tgt_rel = xid(f"{name}.cfg.target.release")

    items = []
    for real, display in file_specs:
        display = display.replace("\\", "/")
        is_res = real.is_dir() or real.suffix in {".xcstrings", ".xcassets", ".rkassets"}
        items.append((
            real, display,
            xid(f"{name}.file.{display}"),
            xid(f"{name}.build.{display}"),
            is_res,
        ))

    group_ids = {"": group_root}

    def gid(rel_dir: str) -> str:
        if rel_dir not in group_ids:
            group_ids[rel_dir] = xid(f"{name}.group.{rel_dir}")
        return group_ids[rel_dir]

    for real, display, rid, bid, is_res in items:
        parent = str(Path(display).parent)
        if parent == ".":
            parent = ""
        if parent:
            acc = []
            for part in Path(display).parent.parts:
                acc.append(part)
                gid("/".join(acc))

    children: dict = {k: [] for k in group_ids}
    for g, id_ in group_ids.items():
        if g == "":
            continue
        parent = str(Path(g).parent)
        if parent == ".":
            parent = ""
        children.setdefault(parent, []).append((id_, Path(g).name, True))
    for real, display, rid, bid, is_res in items:
        parent = str(Path(display).parent)
        if parent == ".":
            parent = ""
        children.setdefault(parent, []).append((rid, Path(display).name, False))

    def pbx_setting_block(sdict: dict, indent: str = "\t\t\t\t") -> str:
        return "\n".join(
            f"{indent}{k} = {quote_setting(sdict[k])};" for k in sorted(sdict)
        )

    project_common = {
        "ALWAYS_SEARCH_USER_PATHS": "NO",
        "CLANG_ENABLE_MODULES": "YES",
        "CLANG_ENABLE_OBJC_ARC": "YES",
        "COPY_PHASE_STRIP": "NO",
        "ENABLE_STRICT_OBJC_MSGSEND": "YES",
        "GCC_NO_COMMON_BLOCKS": "YES",
        "GCC_C_LANGUAGE_STANDARD": "gnu17",
        "CLANG_CXX_LANGUAGE_STANDARD": "gnu++20",
        "MTL_FAST_MATH": "YES",
        "STRING_CATALOG_GENERATE_SWIFT_ASSET_SYMBOL_EXTENSIONS": "YES",
    }
    plat = platform.lower()
    if plat in {"visionos", "vision", "xros"}:
        project_common["SDKROOT"] = "xros"
    elif plat in {"ios", "iphoneos"}:
        project_common["SDKROOT"] = "iphoneos"
    else:
        project_common["SDKROOT"] = "macosx"

    debug_extra = {
        "DEBUG_INFORMATION_FORMAT": "dwarf",
        "ENABLE_TESTABILITY": "YES",
        "GCC_DYNAMIC_NO_PIC": "NO",
        "GCC_OPTIMIZATION_LEVEL": "0",
        "GCC_PREPROCESSOR_DEFINITIONS": "DEBUG=1 $(inherited)",
        "MTL_ENABLE_DEBUG_INFO": "INCLUDE_SOURCE",
        "ONLY_ACTIVE_ARCH": "YES",
        "SWIFT_ACTIVE_COMPILATION_CONDITIONS": "DEBUG",
        "SWIFT_OPTIMIZATION_LEVEL": "-Onone",
    }
    release_extra = {
        "DEBUG_INFORMATION_FORMAT": "dwarf-with-dsym",
        "ENABLE_NS_ASSERTIONS": "NO",
        "MTL_ENABLE_DEBUG_INFO": "NO",
        "SWIFT_COMPILATION_MODE": "wholemodule",
        "SWIFT_OPTIMIZATION_LEVEL": "-O",
        "VALIDATE_PRODUCT": "YES",
    }

    lines: list[str] = []
    a = lines.append
    a("// !$*UTF8*$!")
    a("{")
    a("\tarchiveVersion = 1;")
    a("\tclasses = {")
    a("\t};")
    a("\tobjectVersion = 56;")
    a("\tobjects = {")
    a("")
    a("/* Begin PBXBuildFile section */")
    for real, display, rid, bid, is_res in items:
        kind = "Resources" if is_res else "Sources"
        a(f"\t\t{bid} /* {real.name} in {kind} */ = {{isa = PBXBuildFile; fileRef = {rid} /* {real.name} */; }};")
    a("/* End PBXBuildFile section */")
    a("")
    a("/* Begin PBXFileReference section */")
    a(
        f"\t\t{app_ref} /* {name}.app */ = {{isa = PBXFileReference; "
        f"explicitFileType = wrapper.application; includeInIndex = 0; "
        f"path = {name}.app; sourceTree = BUILT_PRODUCTS_DIR; }};"
    )
    for real, display, rid, bid, is_res in items:
        bn = real.name
        if real.is_dir() and bn.endswith(".xcassets"):
            extra = f'lastKnownFileType = folder.assetcatalog; path = {bn}; sourceTree = "<group>";'
        elif real.is_dir():
            extra = f'lastKnownFileType = folder; path = {bn}; sourceTree = "<group>";'
        else:
            extra = f'lastKnownFileType = {pbx_file_type(real)}; path = {bn}; sourceTree = "<group>";'
        a(f"\t\t{rid} /* {bn} */ = {{isa = PBXFileReference; {extra} }};")
    a("/* End PBXFileReference section */")
    a("")
    a("/* Begin PBXFrameworksBuildPhase section */")
    a(f"\t\t{phase_fw} /* Frameworks */ = {{")
    a("\t\t\tisa = PBXFrameworksBuildPhase;")
    a("\t\t\tbuildActionMask = 2147483647;")
    a("\t\t\tfiles = (")
    a("\t\t\t);")
    a("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    a("\t\t};")
    a("/* End PBXFrameworksBuildPhase section */")
    a("")
    a("/* Begin PBXGroup section */")

    def emit_group(id_: str, gpath: str, comment: str) -> None:
        a(f"\t\t{id_} /* {comment} */ = {{")
        a("\t\t\tisa = PBXGroup;")
        a("\t\t\tchildren = (")
        kids = children.get(gpath, [])
        seen = set()
        groups, files_ = [], []
        for kid_id, kid_name, is_group in kids:
            if kid_id in seen:
                continue
            seen.add(kid_id)
            (groups if is_group else files_).append((kid_id, kid_name))
        groups.sort(key=lambda x: x[1].lower())
        files_.sort(key=lambda x: x[1].lower())
        for kid_id, kid_name in groups + files_:
            a(f"\t\t\t\t{kid_id} /* {kid_name} */,")
        a("\t\t\t);")
        if gpath == "":
            a('\t\t\tsourceTree = "<group>";')
        else:
            component = Path(gpath).name if Path(gpath).name else gpath.split("/")[-1]
            a(f"\t\t\tpath = {quote_setting(component)};")
            a('\t\t\tsourceTree = "<group>";')
        a("\t\t};")

    children.setdefault("", [])
    children[""] = list(children[""]) + [(group_prod, "Products", True)]
    emit_group(group_root, "", name)
    a(f"\t\t{group_prod} /* Products */ = {{")
    a("\t\t\tisa = PBXGroup;")
    a("\t\t\tchildren = (")
    a(f"\t\t\t\t{app_ref} /* {name}.app */,")
    a("\t\t\t);")
    a("\t\t\tname = Products;")
    a('\t\t\tsourceTree = "<group>";')
    a("\t\t};")
    for g, id_ in sorted(group_ids.items(), key=lambda kv: kv[0]):
        if g == "":
            continue
        emit_group(id_, g, Path(g).name if Path(g).name else g)
    a("/* End PBXGroup section */")
    a("")
    a("/* Begin PBXNativeTarget section */")
    a(f"\t\t{target_id} /* {name} */ = {{")
    a("\t\t\tisa = PBXNativeTarget;")
    a(f'\t\t\tbuildConfigurationList = {cfg_list_tgt} /* Build configuration list for PBXNativeTarget "{name}" */;')
    a("\t\t\tbuildPhases = (")
    a(f"\t\t\t\t{phase_src} /* Sources */,")
    a(f"\t\t\t\t{phase_fw} /* Frameworks */,")
    a(f"\t\t\t\t{phase_res} /* Resources */,")
    a("\t\t\t);")
    a("\t\t\tbuildRules = (")
    a("\t\t\t);")
    a("\t\t\tdependencies = (")
    a("\t\t\t);")
    a(f"\t\t\tname = {name};")
    a(f"\t\t\tproductName = {name};")
    a(f"\t\t\tproductReference = {app_ref} /* {name}.app */;")
    a('\t\t\tproductType = "com.apple.product-type.application";')
    a("\t\t};")
    a("/* End PBXNativeTarget section */")
    a("")
    a("/* Begin PBXProject section */")
    a(f"\t\t{project_id} /* Project object */ = {{")
    a("\t\t\tisa = PBXProject;")
    a("\t\t\tattributes = {")
    a("\t\t\t\tBuildIndependentTargetsInParallel = 1;")
    a("\t\t\t\tLastSwiftUpdateCheck = 1600;")
    a("\t\t\t\tLastUpgradeCheck = 1600;")
    a("\t\t\t\tTargetAttributes = {")
    a(f"\t\t\t\t\t{target_id} = {{")
    a("\t\t\t\t\t\tCreatedOnToolsVersion = 16.0;")
    a("\t\t\t\t\t};")
    a("\t\t\t\t};")
    a("\t\t\t};")
    a(f'\t\t\tbuildConfigurationList = {cfg_list_prj} /* Build configuration list for PBXProject "{name}" */;')
    a('\t\t\tcompatibilityVersion = "Xcode 14.0";')
    a("\t\t\tdevelopmentRegion = en;")
    a("\t\t\thasScannedForEncodings = 0;")
    a("\t\t\tknownRegions = (")
    a("\t\t\t\ten,")
    a("\t\t\t\tBase,")
    a("\t\t\t);")
    a(f"\t\t\tmainGroup = {group_root};")
    a(f"\t\t\tproductRefGroup = {group_prod} /* Products */;")
    a('\t\t\tprojectDirPath = "";')
    a('\t\t\tprojectRoot = "";')
    a("\t\t\ttargets = (")
    a(f"\t\t\t\t{target_id} /* {name} */,")
    a("\t\t\t);")
    a("\t\t};")
    a("/* End PBXProject section */")
    a("")
    a("/* Begin PBXResourcesBuildPhase section */")
    a(f"\t\t{phase_res} /* Resources */ = {{")
    a("\t\t\tisa = PBXResourcesBuildPhase;")
    a("\t\t\tbuildActionMask = 2147483647;")
    a("\t\t\tfiles = (")
    for real, display, rid, bid, is_res in items:
        if is_res:
            a(f"\t\t\t\t{bid} /* {real.name} in Resources */,")
    a("\t\t\t);")
    a("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    a("\t\t};")
    a("/* End PBXResourcesBuildPhase section */")
    a("")
    a("/* Begin PBXSourcesBuildPhase section */")
    a(f"\t\t{phase_src} /* Sources */ = {{")
    a("\t\t\tisa = PBXSourcesBuildPhase;")
    a("\t\t\tbuildActionMask = 2147483647;")
    a("\t\t\tfiles = (")
    for real, display, rid, bid, is_res in items:
        if not is_res:
            a(f"\t\t\t\t{bid} /* {real.name} in Sources */,")
    a("\t\t\t);")
    a("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    a("\t\t};")
    a("/* End PBXSourcesBuildPhase section */")
    a("")

    def emit_cfg(cid: str, cname: str, sdict: dict) -> None:
        a(f"\t\t{cid} /* {cname} */ = {{")
        a("\t\t\tisa = XCBuildConfiguration;")
        a("\t\t\tbuildSettings = {")
        a(pbx_setting_block(sdict, "\t\t\t\t"))
        a("\t\t\t};")
        a(f"\t\t\tname = {cname};")
        a("\t\t};")

    a("/* Begin XCBuildConfiguration section */")
    prj_dbg = dict(project_common)
    prj_dbg.update(debug_extra)
    prj_rel = dict(project_common)
    prj_rel.update(release_extra)
    emit_cfg(cfg_prj_dbg, "Debug", prj_dbg)
    emit_cfg(cfg_prj_rel, "Release", prj_rel)
    emit_cfg(cfg_tgt_dbg, "Debug", dict(settings))
    emit_cfg(cfg_tgt_rel, "Release", dict(settings))
    a("/* End XCBuildConfiguration section */")
    a("")
    a("/* Begin XCConfigurationList section */")
    a(f'\t\t{cfg_list_prj} /* Build configuration list for PBXProject "{name}" */ = {{')
    a("\t\t\tisa = XCConfigurationList;")
    a("\t\t\tbuildConfigurations = (")
    a(f"\t\t\t\t{cfg_prj_dbg} /* Debug */,")
    a(f"\t\t\t\t{cfg_prj_rel} /* Release */,")
    a("\t\t\t);")
    a("\t\t\tdefaultConfigurationIsVisible = 0;")
    a("\t\t\tdefaultConfigurationName = Release;")
    a("\t\t};")
    a(f'\t\t{cfg_list_tgt} /* Build configuration list for PBXNativeTarget "{name}" */ = {{')
    a("\t\t\tisa = XCConfigurationList;")
    a("\t\t\tbuildConfigurations = (")
    a(f"\t\t\t\t{cfg_tgt_dbg} /* Debug */,")
    a(f"\t\t\t\t{cfg_tgt_rel} /* Release */,")
    a("\t\t\t);")
    a("\t\t\tdefaultConfigurationIsVisible = 0;")
    a("\t\t\tdefaultConfigurationName = Release;")
    a("\t\t};")
    a("/* End XCConfigurationList section */")
    a("\t};")
    a(f"\trootObject = {project_id} /* Project object */;")
    a("}")
    a("")

    pbx = proj_path / "project.pbxproj"
    pbx.write_text("\n".join(lines), encoding="utf-8")

    ws = proj_path / "project.xcworkspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "contents.xcworkspacedata").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Workspace\n   version = "1.0">\n'
        '   <FileRef\n      location = "self:">\n   </FileRef>\n'
        "</Workspace>\n",
        encoding="utf-8",
    )
    scheme_dir = proj_path / "xcshareddata" / "xcschemes"
    scheme_dir.mkdir(parents=True, exist_ok=True)
    scheme = scheme_dir / f"{name}.xcscheme"
    scheme.write_text(
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<Scheme\n"
        "   LastUpgradeVersion = \"1600\"\n"
        "   version = \"1.7\">\n"
        "   <BuildAction\n"
        "      parallelizeBuildables = \"YES\"\n"
        "      buildImplicitDependencies = \"YES\">\n"
        "      <BuildActionEntries>\n"
        "         <BuildActionEntry\n"
        "            buildForTesting = \"YES\"\n"
        "            buildForRunning = \"YES\"\n"
        "            buildForProfiling = \"YES\"\n"
        "            buildForArchiving = \"YES\"\n"
        "            buildForAnalyzing = \"YES\">\n"
        "            <BuildableReference\n"
        "               BuildableIdentifier = \"primary\"\n"
        f"               BlueprintIdentifier = \"{target_id}\"\n"
        f"               BuildableName = \"{name}.app\"\n"
        f"               BlueprintName = \"{name}\"\n"
        f"               ReferencedContainer = \"container:{name}.xcodeproj\">\n"
        "            </BuildableReference>\n"
        "         </BuildActionEntry>\n"
        "      </BuildActionEntries>\n"
        "   </BuildAction>\n"
        "   <TestAction\n"
        "      buildConfiguration = \"Debug\"\n"
        "      selectedDebuggerIdentifier = \"Xcode.DebuggerFoundation.Debugger.LLDB\"\n"
        "      selectedLauncherIdentifier = \"Xcode.DebuggerFoundation.Launcher.LLDB\"\n"
        "      shouldUseLaunchSchemeArgsEnv = \"YES\"\n"
        "      shouldAutocreateTestPlan = \"YES\">\n"
        "   </TestAction>\n"
        "   <LaunchAction\n"
        "      buildConfiguration = \"Debug\"\n"
        "      selectedDebuggerIdentifier = \"Xcode.DebuggerFoundation.Debugger.LLDB\"\n"
        "      selectedLauncherIdentifier = \"Xcode.DebuggerFoundation.Launcher.LLDB\"\n"
        "      launchStyle = \"0\"\n"
        "      useCustomWorkingDirectory = \"NO\"\n"
        "      ignoresPersistentStateOnLaunch = \"NO\"\n"
        "      debugDocumentVersioning = \"YES\"\n"
        "      debugServiceExtension = \"internal\"\n"
        "      allowLocationSimulation = \"YES\">\n"
        "      <BuildableProductRunnable\n"
        "         runnableDebuggingMode = \"0\">\n"
        "         <BuildableReference\n"
        "            BuildableIdentifier = \"primary\"\n"
        f"            BlueprintIdentifier = \"{target_id}\"\n"
        f"            BuildableName = \"{name}.app\"\n"
        f"            BlueprintName = \"{name}\"\n"
        f"            ReferencedContainer = \"container:{name}.xcodeproj\">\n"
        "         </BuildableReference>\n"
        "      </BuildableProductRunnable>\n"
        "   </LaunchAction>\n"
        "   <ProfileAction\n"
        "      buildConfiguration = \"Release\"\n"
        "      shouldUseLaunchSchemeArgsEnv = \"YES\"\n"
        "      savedToolIdentifier = \"\"\n"
        "      useCustomWorkingDirectory = \"NO\"\n"
        "      debugDocumentVersioning = \"YES\">\n"
        "      <BuildableProductRunnable\n"
        "         runnableDebuggingMode = \"0\">\n"
        "         <BuildableReference\n"
        "            BuildableIdentifier = \"primary\"\n"
        f"            BlueprintIdentifier = \"{target_id}\"\n"
        f"            BuildableName = \"{name}.app\"\n"
        f"            BlueprintName = \"{name}\"\n"
        f"            ReferencedContainer = \"container:{name}.xcodeproj\">\n"
        "         </BuildableReference>\n"
        "      </BuildableProductRunnable>\n"
        "   </ProfileAction>\n"
        "   <AnalyzeAction\n"
        "      buildConfiguration = \"Debug\">\n"
        "   </AnalyzeAction>\n"
        "   <ArchiveAction\n"
        "      buildConfiguration = \"Release\"\n"
        "      revealArchiveInOrganizer = \"YES\">\n"
        "   </ArchiveAction>\n"
        "</Scheme>\n",
        encoding="utf-8",
    )
    return {
        "xcodeproj": str(proj_path),
        "pbxproj": str(pbx),
        "target_id": target_id,
        "project_id": project_id,
        "scheme": str(scheme),
    }


def validate_pbxproj(pbx: Path, expected_sources: list, bundle_id: str) -> list:
    """Structural checks. Does not prove Xcode will accept the file."""
    errs = []
    text = pbx.read_text(encoding="utf-8")
    if not text.startswith("// !$*UTF8*$!"):
        errs.append("missing Xcode pbxproj header")
    depth = 0
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errs.append("unbalanced }")
                break
    if depth != 0:
        errs.append(f"unbalanced braces (depth={depth})")
    for key in (
        "isa = PBXProject",
        "isa = PBXNativeTarget",
        "isa = PBXSourcesBuildPhase",
        "isa = XCBuildConfiguration",
        "isa = XCConfigurationList",
        'productType = "com.apple.product-type.application"',
        "SDKROOT",
        "GENERATE_INFOPLIST_FILE",
        bundle_id,
    ):
        if key not in text:
            errs.append(f"missing {key!r}")
    for src in expected_sources:
        base = Path(src).name
        if base not in text:
            errs.append(f"source not listed in pbxproj: {base}")
    m = re.search(r"rootObject = ([0-9A-F]{24})", text)
    if not m:
        errs.append("rootObject id missing or not 24-char hex")
    elif m.group(1) not in text.split("rootObject")[0]:
        errs.append("rootObject id is not defined in objects")
    return errs


def default_name(root: Path) -> str:
    for p in root.rglob("*App.swift"):
        if ".oro-build" in p.parts or ".git" in p.parts:
            continue
        stem = p.stem
        if stem.endswith("App") and len(stem) > 3:
            return stem[:-3]
    name = re.sub(r"[^A-Za-z0-9_]+", "", root.name) or "OroApp"
    if name[0].isdigit():
        name = "App" + name
    return name


def default_bundle_id(name: str, prefix: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "", name) or "App"
    return f"{prefix}.{slug}"


def display_path(real: Path, root: Path, out: Path) -> str:
    """Path shown in the Xcode group tree, relative to the project dir (`out`)."""
    try:
        return os.path.relpath(real.resolve(), out.resolve())
    except ValueError:
        return str(real.resolve())


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate Xcode project files for a Swift tree.")
    ap.add_argument("--root", required=True, help="Source root (not modified)")
    ap.add_argument("--out", required=True, help="Output directory for project.yml and .xcodeproj")
    ap.add_argument("--name", default="")
    ap.add_argument("--platform", default="visionOS")
    ap.add_argument("--bundle-id", default="")
    ap.add_argument(
        "--bundle-prefix",
        default=os.environ.get("ORO_BUNDLE_PREFIX", "com.caitlynrandels"),
    )
    ap.add_argument("--team", default=os.environ.get("DEVELOPMENT_TEAM", ""))
    ap.add_argument("--root-view", default="")
    ap.add_argument("--print-json", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    if not root.exists():
        print(f"error: source root not found: {root}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)

    files = iter_apple_files(root)
    # If the output dir is a subdirectory of the source root, skip files under
    # it (previous generates). When --out equals --root (in-place), keep them.
    if out.resolve() != root.resolve():
        files = [
            p for p in files
            if out not in p.resolve().parents and p.resolve() != out
        ]
    # Also skip any .xcodeproj already under root (iter already prunes)

    swift_files = [p for p in files if p.suffix == ".swift"]
    if not swift_files:
        print(f"error: no .swift files under {root}", file=sys.stderr)
        return 2

    info = analyze(swift_files)
    # Optional per-app overrides: <root>/oro.json {"name", "bundle_id", "settings": {...}}
    oro_cfg = {}
    oro_json = root / "oro.json"
    if oro_json.exists():
        oro_cfg = json.loads(oro_json.read_text(encoding="utf-8"))
    name = args.name or oro_cfg.get("name") or default_name(root)
    bundle_id = args.bundle_id or oro_cfg.get("bundle_id") or default_bundle_id(name, args.bundle_prefix)
    if args.root_view:
        info["root_view"] = args.root_view

    generated_files: list[Path] = []
    if not info["has_main"]:
        wrapper_path = out / "Generated" / "OroGeneratedApp.swift"
        write_wrapper(wrapper_path, info["root_view"])
        generated_files.append(wrapper_path)
        info["generated_wrapper"] = str(wrapper_path)
        info["wrapper_root_view"] = info["root_view"]
    else:
        info["generated_wrapper"] = None

    settings = platform_settings(args.platform, info, args.team, bundle_id, name)
    if oro_cfg.get("settings"):
        rel_root = os.path.relpath(root, out)
        for k, v in oro_cfg["settings"].items():
            settings[k] = str(v).replace("$(ORO_ROOT)", rel_root)
        info["oro_json"] = str(oro_json)
    for k in oro_cfg.get("remove_settings", []):
        settings.pop(k, None)
    all_sources = list(files) + generated_files

    def path_for_spec(p: Path) -> str:
        try:
            return os.path.relpath(p.resolve(), out)
        except ValueError:
            return str(p.resolve())

    yml = out / "project.yml"
    write_project_yml(
        yml, name, args.platform,
        [{"path": path_for_spec(p)} for p in all_sources],
        settings, bundle_id,
    )

    file_specs = [(p, display_path(p, root, out)) for p in all_sources]
    xcode = write_xcodeproj(out, name, file_specs, settings, args.platform)

    errors = validate_pbxproj(
        Path(xcode["pbxproj"]),
        [p.name for p in all_sources if p.suffix == ".swift"],
        bundle_id,
    )
    info.update({
        "name": name,
        "bundle_id": bundle_id,
        "platform": args.platform,
        "source_root": str(root),
        "out": str(out),
        "project_yml": str(yml),
        "swift_files": [str(p) for p in swift_files],
        "apple_files": [str(p) for p in files],
        "validation_errors": errors,
        "team": args.team,
    })
    info.update(xcode)
    if args.print_json:
        print(json.dumps(info, indent=2))
    else:
        print(f"name: {name}")
        print(f"bundle_id: {bundle_id}")
        print(f"platform: {args.platform}")
        print(f"has_main: {info['has_main']}")
        print(f"root_view: {info['root_view']}")
        print(f"project_yml: {yml}")
        print(f"xcodeproj: {xcode['xcodeproj']}")
        if info.get("generated_wrapper"):
            print(f"generated_wrapper: {info['generated_wrapper']}")
        if info["missing_types"]:
            print("missing_types: " + ", ".join(info["missing_types"]))
        if info["uses_camera"]:
            print("uses_camera: yes (NSCameraUsageDescription added)")
        else:
            print("uses_camera: no")
        if errors:
            print("validation_errors:")
            for e in errors:
                print(f"  - {e}")
            return 1
        print("validation: ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
