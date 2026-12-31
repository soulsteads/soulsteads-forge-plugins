"""Prepared build identities for evidence-only campaigns; assertions are not attestations."""

import re

# Stable plan keys, including existing shorthand for the Router.
PRODUCTS = {
    "suite": "soulsteads",
    "router": "soulsteads-model-router",
    "model-router": "soulsteads-model-router",
    "acp": "soulsteads-acp",
    "chat-connector": "soulsteads-chat-connector",
    "platform": "soulsteads-platform",
    "forge-plugins": "soulsteads-forge-plugins",
}
PRODUCTS.update(
    {
        name: "soulsteads-agent-" + name
        for name in (
            "home",
            "forge",
            "harness",
            "manager",
            "messaging",
            "workboard",
            "skillstore",
            "gateway",
            "computer",
            "voice",
        )
    }
)
for product in list(PRODUCTS.values()):
    PRODUCTS[product] = product

IDENTITY = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64}|sha256:[0-9a-f]{64})")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(value):
    return isinstance(value, str) and bool(IDENTITY.fullmatch(value))


def bindings(profile, revision):
    """Derive build keys from the tracked profiles and explicit prepared declarations."""
    require(profile["revision"] == revision, "Profile uses a different plan")
    products = profile["products"]
    declarations = profile["build_declarations"]
    require(
        isinstance(products, dict) and isinstance(declarations, dict),
        "Malformed build profile",
    )
    for repo, item in products.items():
        require(
            isinstance(item, dict)
            and pinned(item.get("revision"))
            and isinstance(item.get("cases"), list),
            "Invalid product revision or cases",
        )
    expected = {
        key: (products[repo]["revision"], repo)
        for key, repo in PRODUCTS.items()
        if repo in products
    }
    expected["plan"] = (revision, "plan")
    for key, item in declarations.items():
        require(
            isinstance(key, str) and key and key.strip() == key and key != "plan",
            "Invalid prepared build key",
        )
        require(
            isinstance(item, dict)
            and set(item) == {"product", "revision", "identity"}
            and pinned(item["identity"]),
            "Build declarations need a pinned identity",
        )
        repo = item["product"]
        if key in PRODUCTS:
            require(repo == PRODUCTS[key], "Build key is bound to a different product")
        if repo is None:
            require(
                item["revision"] is None and key not in PRODUCTS,
                "A known product requires its prepared source revision",
            )
        else:
            require(
                isinstance(repo, str) and repo in products
                and item["revision"] == products[repo]["revision"],
                "Artifact declaration uses a stale or missing product revision",
            )
        expected[key] = (item["identity"], repo)
    return expected


def check_scope(profile, record, revision):
    """Reject mismatched/unknown recorded identities. Blank pending templates are allowed."""
    expected = bindings(profile, revision)
    scope = record["scope"]
    builds = scope.get("builds")
    require(isinstance(builds, dict), "Missing build identities")
    case = record["test_id"]
    matched = False
    for key, identity in builds.items():
        require(isinstance(identity, str), "Malformed recorded build identity")
        if not identity:
            continue
        # An exact variant-specific runtime declaration takes precedence.
        label = (
            "model-runtime:" + scope.get("model", "") if key == "model-runtime" else key
        )
        label = label if label in expected else key
        require(
            label in expected and identity == expected[label][0],
            "Recorded build is not part of the prepared profile: " + key,
        )
        repo = expected[label][1]
        matched |= (
            repo == "plan" and case == "HARNESS-RUN-01"
            or repo in profile["products"]
            and case in profile["products"][repo]["cases"]
        )
    if any(builds.values()):
        require(
            matched,
            "Record has no build associated with this prepared product or plan case",
        )
