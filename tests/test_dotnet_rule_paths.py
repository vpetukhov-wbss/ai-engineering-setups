"""Static activation examples for shipped rule globs. Does not launch Claude Code."""
import glob
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "setups/dotnet/.claude/rules"
MAUI = ROOT / "overlays/maui-cross-platform/.claude/rules"
COMPOSE = ("compose.yml", "compose.yaml", "docker-compose.yml", "docker-compose.yaml",
           "infra/compose.local.yaml", "infra/docker-compose.staging.yml")
CI = (".github/workflows/validate.yml", "azure-pipelines.yaml", "ci/azure-pipelines.test.yml")

# Each rule has required examples and counterexamples from mixed .NET workspaces.
CASES = {
    "dotnet-csharp": (
        ("Directory.Build.props", "Directory.Packages.props", "src/Directory.Build.targets",
         "global.json", "App.slnx", "src/Shop.Api/App.csproj", "src/Web/Checkout.razor.cs"),
        ("src/Web/Checkout.razor", "infra/compose.local.yaml")),
    "dotnet-async-concurrency": (
        ("Orders.cs", "src/Web/Checkout.razor", "Views/Order.cshtml", "App/Page.xaml.cs"),
        ("Directory.Build.props", "src/Web/Checkout.razor.css")),
    "dotnet-distributed-locking": (
        (*COMPOSE, "src/QueueWorker.cs", "src/StockSeeder.cs", "Jobs/Cleanup.cs",
         "src/Workers/Nightly/Dispatch.cs", "Payments/SendOutboxBatch.cs"),
        ("src/Shop.Api/Orders.cs", "src/Web/Checkout.razor.cs", "src/Shop.Api/App.csproj")),
    "infrastructure": (
        (*COMPOSE, *CI, "Dockerfile", "infra/Dockerfile.api", "Jenkinsfile", "infra/app.bicep"),
        ("docs/compose.md", "src/Shop.Api/Orders.cs")),
    "tests": (
        ("tests/App/CheckoutSpec.cs", "src/tests/Helpers.cs", "Tests/CheckoutFixture.cs",
         "src/Foo.Tests/CheckoutSpec.cs", "src/Foo.Tests/Fixture.cs",
         "src/Shop.IntegrationTests/Orders.cs", "features/OrderTests.cs", "StockSpec.cs",
         "features/Order.Test.cs", "src/Stock_Test.cs", "tests/CheckoutTest.cs"),
        ("src/Shop.Api/Orders.cs", "src/Latest.cs")),
    "razor-blazor": (
        ("src/Web/Checkout.razor", "src/Web/Checkout.razor.cs", "src/Web/Checkout.razor.css",
         "src/Web/Index.cshtml", "src/Web/Index.cshtml.cs"),
        ("App/Page.xaml.cs", "src/Shop.Api/Orders.cs")),
    "maui": (
        ("src/App/ViewModels/CheckoutViewModel.cs", "src/App/ViewModels/Checkout.cs",
         "CheckoutViewModel.cs", "App/Page.xaml.cs", "MauiProgram.cs"),
        ("src/Web/Checkout.razor", "src/Shop.Api/Orders.cs")),
    "maui-xaml-mvvm": (
        ("src/App/ViewModels/CheckoutViewModel.cs", "src/App/ViewModels/Checkout.cs",
         "App/Page.xaml.cs", "App/Page.xaml", "MauiProgram.cs"),
        ("src/Web/Checkout.razor", "src/Shop.Api/Orders.cs")),
    "maui-android-platform": (
        ("App/Platforms/Android/MainActivity.cs", "AndroidManifest.xml"),
        ("App/Platforms/iOS/AppDelegate.cs", "App/Platforms/Windows/App.xaml.cs")),
    "maui-apple-platform": (
        ("App/Platforms/iOS/AppDelegate.cs", "App/Platforms/MacCatalyst/AppDelegate.cs",
         "App/PrivacyInfo.xcprivacy", "Entitlements.plist"),
        ("App/Platforms/Android/MainActivity.cs", "AndroidManifest.xml")),
    "maui-desktop-platform": (
        ("App/Platforms/Windows/App.xaml.cs", "App/Platforms/MacCatalyst/AppDelegate.cs",
         "Package.appxmanifest"),
        ("App/Platforms/iOS/AppDelegate.cs", "App/Platforms/Android/MainActivity.cs")),
    "maui-hybrid-ui": (
        ("MauiProgram.cs", "App/MainPage.xaml", "Hybrid/Index.razor",
         "src/Shop.Maui/Pages/Home.razor.cs", "src/Mobile/Checkout.razor.css"),
        ("src/Web/Checkout.razor", "src/Web/Checkout.razor.cs", "src/Web/Checkout.razor.css")),
    "maui-tests-and-distribution": (
        (*CI, "App/Shop.Maui.csproj", "src/Directory.Build.targets"),
        ("App/Platforms/Android/MainActivity.cs", "src/Web/Checkout.razor")),
}


class DotnetRulePaths(unittest.TestCase):
    def test_scoped_globs(self):
        rules = {p.stem: p for folder in (BASE, MAUI) for p in folder.glob("*.md")}
        self.assertEqual(set(rules), set(CASES))
        with tempfile.TemporaryDirectory() as root:
            for hits, misses in CASES.values():
                for rel in (*hits, *misses):
                    path = Path(root) / rel
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
            for name, (hits, misses) in CASES.items():
                with self.subTest(rule=name):
                    # The shipped YAML subset uses one double-quoted glob per line.
                    header = rules[name].read_text(encoding="utf-8").split("\n---\n", 1)[0]
                    self.assertTrue(header.startswith("---\npaths:\n"))
                    matched = set()
                    for line in header.splitlines()[2:]:
                        pattern = json.loads(line.strip().removeprefix("- "))
                        self.assertFalse(Path(pattern).anchor)
                        self.assertNotIn("..", Path(pattern).parts)
                        matched.update(Path(path).as_posix() for path in
                                       glob.glob(pattern, root_dir=root, recursive=True))
                    self.assertEqual(set(hits) - matched, set(), "missing matches")
                    self.assertEqual(set(misses) & matched, set(), "unrelated matches")


if __name__ == "__main__":
    unittest.main()
