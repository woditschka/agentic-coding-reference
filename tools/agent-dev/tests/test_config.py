#!/usr/bin/env python3
"""Tests for agent_dev_config: the first-match-wins squid policy order and the fail-closed reader."""

import dataclasses
import ipaddress
import json
import pathlib
import re
import tempfile
import unittest

import agent_dev_config as c

from tests.support import (
    SOME_DOMAIN,
    SOME_MODEL_TAG,
    SOME_OPUS_PIN,
    SOME_RO,
    SOME_RW,
    SOME_SONNET_PIN,
    SOME_SUBNET,
    SOME_V6_SUBNET,
)

LAUNCHER = pathlib.Path(__file__).resolve().parent.parent / "agent-dev"

SOME_HOME = "/home/u"
SOME_SOURCE = "somefile.toml"
ANY_WHAT = "t"

# The values the launcher passes for the IDE bridge and the session label.
IDE_GATEWAY_NAME = "host.docker.internal"
SOME_IDE_GATEWAY_ADDRESS = "172.17.0.1"
SOME_IDE_PORT = 64342
PORT_ABOVE_MAX = c.MAX_PORT + 1
LAUNCHER_LABEL = "claude-dev-123-4567"
SOME_TOOL = "claude-dev"
SOME_PATH_REGEX = "^/some/path$"

CLIENT_RESTRICTION = "http_access deny !session"
PLAINTEXT_DENY = "http_access deny !CONNECT"
IDE_PINHOLE = "http_access allow session ide_host ide_port"
OW_ESCAPE_DENY = "http_access deny ow_port ow_escaped"
OW_ALLOW = "http_access allow session ow_port POST ow_paths"
OW_PORT_DENY = "http_access deny ow_port"
PRIVATE_DENY = "http_access deny to_private"
PRIVATE_V6_DENY = "http_access deny to_private6"
PORT_RESTRICTION = "http_access deny CONNECT !SSL_ports"
NUMERIC_HOST_DENY = "http_access deny numeric_host"
UNLISTED_DENY = "http_access deny !allowed"
ALLOW_LIST_RULE = "http_access allow session allowed"
OPEN_MODE_RULE = "http_access allow session"
DENY_ALL = "http_access deny all"
ACCESS_DIRECTIVES = ("http_access", "never_direct", "cache_peer_access")
# The squid ACL types that compare a host name, and the flag that stops a
# reverse lookup for a numeric host.
NAME_ACL_TYPES = ("dstdomain", "dstdom_regex")
NO_LOOKUP_FLAG = "-n"
NUMERIC_HOSTS = (
    "203.0.113.7",
    "3405803783",
    "0313.0.0161.07",
    "0xcb.0x0.0x71.0x7",
    "0xcb007107",
    "[2001:db8::7]",
)
NAMED_HOSTS = (
    "api.anthropic.com",
    "1password.com",
    "0xcafe.de",
    "host.docker.internal",
)

# Every destination class the private deny covers: host, LAN, metadata, carrier NAT.
LOOPBACK_V4 = "127.0.0.0/8"
LOOPBACK_V6 = "::1/128"
RFC1918_RANGES = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
LINK_LOCAL_METADATA = "169.254.0.0/16"
CARRIER_NAT = "100.64.0.0/10"
# The IPv6 routes to the same places: NAT64 and 6to4 embed an IPv4 address,
# unique-local is the LAN, link-local is the host's own segment.
NAT64_RANGE = "64:ff9b::/96"
SIX_TO_FOUR_RANGE = "2002::/16"
UNIQUE_LOCAL_RANGE = "fc00::/7"
LINK_LOCAL_V6_RANGE = "fe80::/10"
# Squid holds every IPv4 destination in this mapped form, so a deny on it
# refuses all IPv4 egress.
V4_MAPPED_RANGE = ipaddress.ip_network("::ffff:0:0/96")
# Rejected by name into the egress log on every launch.
SQUID_6_REJECTED_DIRECTIVES = ("dns_v4_first",)

VALID_DOMAINS = ("api.anthropic.com", ".github.com", "a-b.example.co.uk")
REFUSED_DOMAIN_SHAPES = (
    "https://x.com",
    "x.com:443",
    "10.0.0.0/8",
    "x.com/path",
    "1.2.3.4",
    "::1",
    "x com",
    "",
    ".",
    "..x.com",
    "-x.com",
    "x.com.",
    "x.com-",
)
# Forms an address parser reads as an address and the dotted-quad check does not.
SHORTHAND_ADDRESSES = ("192.168.1", "127.1", "0x7f000001", "2130706433")
# Names of the machine that resolves them: for the proxy, its own container.
LOOPBACK_PEERS = (
    "localhost",
    "foo.localhost",
    "127.0.0.1",
    "127.0.0.1.",
    "127.1",
    "0x7f.1",
    "2130706433",
    "0.0.0",
)
REFUSED_TOKEN_SHAPES = ("", "a b", "a\tb", "a#b", 'a"b')
# ipaddress reads the text after a percent sign as an IPv6 zone and accepts
# any character in it.
SUBNET_WITH_A_LINE_BREAK_IN_ITS_ZONE = "fe80::%x\nhttp_access allow all/64"
SUBNET_WITH_A_ZONE = "fe80::%eth0/64"
SUBNET_WITH_A_PREFIX_TOO_LONG = "172.30.0.0/33"
ESCAPE = "\x1b"
CONTROL_CHARACTERS = (ESCAPE, "\r", "\n", "\x00", "\x7f", "\x9b")


def toml_escaped(character: str) -> str:
    """Spell one character as the escape a TOML basic string carries it in."""
    return f"\\u{ord(character):04x}"


# The [open-weight] table: a peer on the host or on the LAN, and the model map.
SOME_LAN_PEER = "192.168.1.123"
SOME_OW_PORT = 11434
MESSAGES_PATH = "/v1/messages"
SOME_REGISTRY_MODEL_TAG = "hf.co/org/model:q8"
REFUSED_PEER_SHAPES = (
    "http://x",
    "x:11434",
    "h\nhttp_access allow all",
    "a b",
    "",
    "-x",
    "--help",
    "::1",
)
REFUSED_MODEL_TOKENS = (
    "a b",
    "",
    "-x",
    "--tag",
    "a\x1bb",
    "a\nb",
    "\u00e9",
    "a=b",
    "a=",
)
OW_MODELS_TOML = (
    f'[open-weight.models]\n"{SOME_OPUS_PIN}" = "{SOME_MODEL_TAG}"\n'
    f'"{SOME_SONNET_PIN}" = "{SOME_REGISTRY_MODEL_TAG}"\n'
)


def a_policy() -> c.ProxyPolicy:
    return c.ProxyPolicy(
        subnets=(SOME_SUBNET,),
        mode="allow-list",
        allow=(SOME_DOMAIN,),
        tool=SOME_TOOL,
        label=SOME_TOOL,
        mandatory_host=SOME_DOMAIN,
    )


def an_ow_policy(**overrides) -> c.OpenWeightPolicy:
    base = c.OpenWeightPolicy(
        gateway=IDE_GATEWAY_NAME, port=SOME_OW_PORT, path_regex=SOME_PATH_REGEX
    )
    return dataclasses.replace(base, **overrides)


def an_ow_config(**overrides) -> c.OpenWeightConfig:
    base = c.OpenWeightConfig(
        models=(
            (SOME_OPUS_PIN, SOME_MODEL_TAG),
            (SOME_SONNET_PIN, SOME_REGISTRY_MODEL_TAG),
        ),
        model=SOME_OPUS_PIN,
    )
    return dataclasses.replace(base, **overrides)


def a_config() -> c.Config:
    return c.Config(rw=(SOME_RW,), ro=(SOME_RO,), allow=(SOME_DOMAIN,))


def squid_conf(**overrides):
    return c.emit_squid_conf(dataclasses.replace(a_policy(), **overrides))


def rules(text):
    return [line for line in text.splitlines() if line.startswith("http_access")]


def by_length(name: str) -> tuple[int, str]:
    """Rank the shortest name first: an order no engine default would produce."""
    return len(name), name


def acls_named_before_their_definition(text: str) -> list[str]:
    """List every ACL an access directive names above the line that defines it."""
    defined = {"all"}
    early = []
    for line in text.splitlines():
        words = line.split()
        if words[:1] == ["acl"]:
            defined.add(words[1])
        elif words[:1] and words[0] in ACCESS_DIRECTIVES:
            verb = next(i for i, word in enumerate(words) if word in ("allow", "deny"))
            named = [word.lstrip("!") for word in words[verb + 1 :]]
            early += [name for name in named if name not in defined]
    return early


def launcher_read_keys() -> set[str]:
    """Collect the setting names the launcher's read loop has a case arm for."""
    # The launcher reads two documents with this loop shape; the settings one
    # follows the config module's `settings` verb.
    text = LAUNCHER.read_text().split('config_py settings "$CONFIG"', 1)[1]
    body = text.split("done <<EOF", 1)[0].rsplit("while IFS= read -r line", 1)[1]
    return {
        line.split(")", 1)[0].strip()
        for line in body.splitlines()
        if ")" in line and line.strip() and not line.strip().startswith("#")
    }


class PolicyOrder(unittest.TestCase):
    def test_the_first_rule_restricts_the_client_and_the_last_denies_all(self):
        r = rules(squid_conf())
        self.assertEqual(r[0], CLIENT_RESTRICTION)
        self.assertEqual(r[-1], DENY_ALL)

    def test_plaintext_is_denied_before_anything_is_allowed(self):
        r = rules(squid_conf())
        first_allow = next(
            i for i, line in enumerate(r) if line.startswith("http_access allow")
        )
        self.assertLess(r.index(PLAINTEXT_DENY), first_allow)

    def test_the_private_denies_sit_above_the_allow_list(self):
        # An allow-listed name resolving into the host or LAN must not
        # connect, over either address family.
        r = rules(squid_conf())
        self.assertLess(r.index(PRIVATE_DENY), r.index(ALLOW_LIST_RULE))
        self.assertLess(r.index(PRIVATE_V6_DENY), r.index(ALLOW_LIST_RULE))

    def test_an_unlisted_name_is_refused_before_a_rule_looks_an_address_up(self):
        # A dst rule makes the proxy resolve the name, and the query itself
        # would carry a refused name out.
        r = rules(squid_conf(ide_gateway=IDE_GATEWAY_NAME, ide_port=SOME_IDE_PORT))
        refusal = r.index(UNLISTED_DENY)
        self.assertLess(r.index(IDE_PINHOLE), refusal)
        self.assertLess(refusal, r.index(PRIVATE_DENY))
        self.assertLess(refusal, r.index(PRIVATE_V6_DENY))

    def test_open_mode_names_no_allow_list(self):
        self.assertNotIn("allowed", squid_conf(mode="open"))

    def test_the_ide_pinhole_sits_above_the_private_deny(self):
        # The IDE is reached at a private address, so a pinhole below the
        # private deny would never match.
        r = rules(squid_conf(ide_gateway=IDE_GATEWAY_NAME, ide_port=SOME_IDE_PORT))
        self.assertLess(r.index(IDE_PINHOLE), r.index(PRIVATE_DENY))

    def test_the_port_restriction_sits_below_the_pinhole_and_above_the_allow_list(
        self,
    ):
        r = rules(squid_conf(ide_gateway=IDE_GATEWAY_NAME, ide_port=SOME_IDE_PORT))
        restriction = r.index(PORT_RESTRICTION)
        self.assertLess(r.index(IDE_PINHOLE), restriction)
        self.assertLess(restriction, r.index(ALLOW_LIST_RULE))

    def test_a_numeric_host_is_refused_below_the_pinhole_and_above_the_allow_list(
        self,
    ):
        # A numeric host whose reverse name is on the list must not match it;
        # the IDE gateway may be an address, so its pinhole sits above.
        r = rules(
            squid_conf(ide_gateway=SOME_IDE_GATEWAY_ADDRESS, ide_port=SOME_IDE_PORT)
        )
        refusal = r.index(NUMERIC_HOST_DENY)
        self.assertLess(r.index(IDE_PINHOLE), refusal)
        self.assertLess(refusal, r.index(ALLOW_LIST_RULE))

    def test_every_rule_that_compares_a_name_does_no_reverse_lookup(self):
        text = squid_conf(ide_gateway=IDE_GATEWAY_NAME, ide_port=SOME_IDE_PORT)
        name_acls = [
            line.split()
            for line in text.splitlines()
            if line.startswith("acl ") and line.split()[2] in NAME_ACL_TYPES
        ]
        self.assertEqual(
            {words[1] for words in name_acls}, {"allowed", "ide_host", "numeric_host"}
        )
        for words in name_acls:
            with self.subTest(acl=words[1]):
                self.assertEqual(words[3], NO_LOOKUP_FLAG)

    def test_open_mode_admits_a_public_numeric_host(self):
        self.assertNotIn(NUMERIC_HOST_DENY, rules(squid_conf(mode="open")))

    def test_open_mode_keeps_every_deny_above_its_allow_rule(self):
        r = rules(squid_conf(mode="open"))
        self.assertIn(OPEN_MODE_RULE, r)
        self.assertNotIn(ALLOW_LIST_RULE, r)
        for rule in (
            CLIENT_RESTRICTION,
            PLAINTEXT_DENY,
            PRIVATE_DENY,
            PRIVATE_V6_DENY,
            PORT_RESTRICTION,
        ):
            self.assertLess(r.index(rule), r.index(OPEN_MODE_RULE))

    def test_every_acl_is_defined_above_the_first_line_that_names_it(self):
        # squid resolves an ACL where it is named; a use above its definition
        # aborts the proxy at startup.
        text = squid_conf(
            open_weight=an_ow_policy(),
            ide_gateway=IDE_GATEWAY_NAME,
            ide_port=SOME_IDE_PORT,
        )
        self.assertEqual(acls_named_before_their_definition(text), [])


class OwReversePort(unittest.TestCase):
    """The --ow listener: one fixed origin, one request shape, nothing else on that port."""

    def test_the_reverse_port_block_sits_between_the_client_restriction_and_the_forward_rules(
        self,
    ):
        # The block precedes the plaintext and private denies: the request is
        # plain HTTP and the peer sits at a private address. Inside it the
        # escape deny comes first and the port's own deny last, so a model
        # pull, a listing or another method reaches no later allow. Every
        # rule the forward port had stays, in its order.
        with_ow = rules(squid_conf(open_weight=an_ow_policy()))
        self.assertEqual(with_ow[1:4], [OW_ESCAPE_DENY, OW_ALLOW, OW_PORT_DENY])
        self.assertEqual(with_ow[:1] + with_ow[4:], rules(squid_conf()))

    def test_the_escape_rule_matches_every_percent_sign(self):
        # squid matches the decoded path, so %00 would end the match early
        # while the raw bytes reach the peer; a rule naming one escape would
        # leave the others.
        lines = squid_conf(open_weight=an_ow_policy()).splitlines()
        self.assertIn("acl ow_escaped urlpath_regex %", lines)

    def test_the_admitted_shape_is_the_given_regex_verbatim(self):
        lines = squid_conf(open_weight=an_ow_policy()).splitlines()
        self.assertIn(f"acl ow_paths urlpath_regex {SOME_PATH_REGEX}", lines)

    def test_the_listener_is_an_accelerator_with_the_peer_as_its_only_origin(self):
        text = squid_conf(open_weight=an_ow_policy())
        self.assertIn(
            f"http_port {c.OW_PROXY_PORT} accel defaultsite={IDE_GATEWAY_NAME} "
            "no-vhost name=ow",
            text,
        )
        self.assertIn(
            f"cache_peer {IDE_GATEWAY_NAME} parent {SOME_OW_PORT} 0 no-query "
            "originserver no-digest name=ow",
            text,
        )
        self.assertIn("never_direct allow ow_port", text)
        self.assertIn("cache_peer_access ow deny all", text)

    def test_a_lan_peer_is_the_origin_as_given(self):
        text = squid_conf(open_weight=an_ow_policy(gateway=SOME_LAN_PEER))
        self.assertIn(f"cache_peer {SOME_LAN_PEER} parent", text)

    def test_no_ow_means_no_listener_and_no_peer(self):
        text = squid_conf()
        self.assertNotIn(str(c.OW_PROXY_PORT), text)
        self.assertNotIn("cache_peer", text)
        self.assertNotIn("ow_port", text)

    def test_an_unresolved_host_peer_and_a_bad_port_are_refused(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(open_weight=an_ow_policy(gateway=c.OW_PEER_HOST))
        for port in (0, PORT_ABOVE_MAX):
            with self.subTest(port=port), self.assertRaises(c.ConfigError):
                squid_conf(open_weight=an_ow_policy(port=port))

    def test_a_newline_in_the_peer_cannot_forge_a_directive(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(open_weight=an_ow_policy(gateway="h\nhttp_access allow all"))


class OpenWeightPolicyResolution(unittest.TestCase):
    def test_a_host_peer_resolves_to_the_engine_gateway(self):
        cfg = dataclasses.replace(a_config(), open_weight=an_ow_config())
        policy = c.open_weight_policy(cfg, IDE_GATEWAY_NAME, SOME_PATH_REGEX)
        self.assertEqual(policy.gateway, IDE_GATEWAY_NAME)
        self.assertEqual(policy.port, c.OW_DEFAULT_PORT)

    def test_a_named_peer_passes_through_untouched(self):
        cfg = dataclasses.replace(
            a_config(), open_weight=an_ow_config(peer=SOME_LAN_PEER)
        )
        self.assertEqual(
            c.open_weight_policy(cfg, IDE_GATEWAY_NAME, SOME_PATH_REGEX).gateway,
            SOME_LAN_PEER,
        )

    def test_a_host_peer_without_a_gateway_and_a_missing_table_are_refused(self):
        with self.assertRaises(c.ConfigError):
            c.open_weight_policy(
                dataclasses.replace(a_config(), open_weight=an_ow_config()),
                None,
                SOME_PATH_REGEX,
            )
        with self.assertRaises(c.ConfigError):
            c.open_weight_policy(a_config(), IDE_GATEWAY_NAME, SOME_PATH_REGEX)


class PolicyContent(unittest.TestCase):
    def test_the_client_acl_is_the_given_subnet(self):
        self.assertIn(f"acl session src {SOME_SUBNET}\n", squid_conf())

    def test_a_second_subnet_joins_the_client_acl(self):
        conf = squid_conf(subnets=(SOME_SUBNET, SOME_V6_SUBNET))
        self.assertIn(f"acl session src {SOME_SUBNET} {SOME_V6_SUBNET}\n", conf)

    def test_a_policy_without_a_subnet_is_refused(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(subnets=())

    def test_a_bad_second_subnet_is_refused(self):
        for subnet in (SUBNET_WITH_A_PREFIX_TOO_LONG, SUBNET_WITH_A_ZONE):
            with (
                self.subTest(subnet=subnet),
                self.assertRaises((c.ConfigError, ValueError)),
            ):
                squid_conf(subnets=(SOME_SUBNET, subnet))

    def test_the_private_ranges_cover_host_lan_and_metadata(self):
        text = squid_conf()
        for cidr in (
            LOOPBACK_V4,
            LOOPBACK_V6,
            *RFC1918_RANGES,
            LINK_LOCAL_METADATA,
            CARRIER_NAT,
        ):
            self.assertIn(cidr, text)

    def test_the_v6_ranges_cover_translated_tunnelled_and_local_destinations(self):
        acl = next(
            line
            for line in squid_conf().splitlines()
            if line.startswith("acl to_private6 dst ")
        )
        for cidr in (
            NAT64_RANGE,
            SIX_TO_FOUR_RANGE,
            UNIQUE_LOCAL_RANGE,
            LINK_LOCAL_V6_RANGE,
        ):
            with self.subTest(cidr=cidr):
                self.assertIn(cidr, acl.split())

    def test_the_v6_deny_never_carries_the_v4_mapped_range(self):
        for entry in c.PRIVATE_V6:
            net = ipaddress.ip_network(entry)
            self.assertFalse(
                net.subnet_of(V4_MAPPED_RANGE) or V4_MAPPED_RANGE.subnet_of(net)
            )

    def test_directives_squid_6_rejects_are_absent(self):
        for directive in SQUID_6_REJECTED_DIRECTIVES:
            self.assertNotIn(directive, squid_conf())

    def test_a_visible_hostname_is_set(self):
        # Without one squid can abort at startup on an unresolvable hostname.
        self.assertIn("visible_hostname claude-dev-proxy", squid_conf())

    def test_caching_is_off(self):
        self.assertIn("cache deny all", squid_conf())

    def test_the_pinger_is_off(self):
        # It needs raw ICMP sockets, which cap-drop=ALL denies; left on, it
        # writes a FATAL into the egress log on every launch.
        self.assertIn("pinger_enable off", squid_conf())

    def test_a_named_gateway_uses_dstdomain_and_an_address_uses_dst(self):
        self.assertIn(
            f"acl ide_host dstdomain {NO_LOOKUP_FLAG} {IDE_GATEWAY_NAME}",
            squid_conf(ide_gateway=IDE_GATEWAY_NAME, ide_port=SOME_IDE_PORT),
        )
        self.assertIn(
            f"acl ide_host dst {SOME_IDE_GATEWAY_ADDRESS}",
            squid_conf(ide_gateway=SOME_IDE_GATEWAY_ADDRESS, ide_port=SOME_IDE_PORT),
        )

    def test_the_numeric_host_patterns_match_every_address_form_and_no_name(self):
        patterns = [re.compile(text) for text in c.NUMERIC_HOST_REGEXES]
        for host in NUMERIC_HOSTS:
            with self.subTest(host=host):
                self.assertTrue(any(p.search(host) for p in patterns))
        for host in NAMED_HOSTS:
            with self.subTest(host=host):
                self.assertFalse(any(p.search(host) for p in patterns))

    def test_the_numeric_host_rule_carries_the_patterns_verbatim(self):
        self.assertIn(
            f"acl numeric_host dstdom_regex {NO_LOOKUP_FLAG} "
            f"{' '.join(c.NUMERIC_HOST_REGEXES)}",
            squid_conf(),
        )

    def test_no_ide_means_no_pinhole(self):
        self.assertNotIn("ide_host", squid_conf())


class PolicyRefusals(unittest.TestCase):
    def test_an_empty_allow_list_is_refused(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(allow=())

    def test_open_mode_needs_no_allow_list(self):
        self.assertIn(OPEN_MODE_RULE, squid_conf(mode="open", allow=()))

    def test_a_bad_subnet_mode_or_port_is_refused(self):
        with self.assertRaises(ValueError):
            squid_conf(subnets=(SUBNET_WITH_A_PREFIX_TOO_LONG,))
        with self.assertRaises(c.ConfigError):
            squid_conf(mode="whatever")
        for port in (0, PORT_ABOVE_MAX):
            with self.subTest(port=port), self.assertRaises(c.ConfigError):
                squid_conf(ide_gateway=IDE_GATEWAY_NAME, ide_port=port)

    def test_half_an_ide_bridge_is_refused(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(ide_gateway=IDE_GATEWAY_NAME)


class InterpolatedValueValidation(unittest.TestCase):
    """The label and the gateway land in squid.conf raw, above every deny, so a newline in either would forge a directive."""

    def test_a_newline_in_the_label_cannot_forge_a_directive(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(label="x\nhttp_access allow all\n# ")

    def test_a_newline_in_the_tool_name_cannot_forge_a_directive(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(tool="x\nhttp_access allow all\n# ")

    def test_a_line_break_in_a_subnets_zone_cannot_forge_a_directive(self):
        for subnet in (SUBNET_WITH_A_LINE_BREAK_IN_ITS_ZONE, SUBNET_WITH_A_ZONE):
            with self.subTest(subnet=subnet), self.assertRaises(c.ConfigError):
                squid_conf(subnets=(subnet,))

    def test_a_newline_in_the_ide_gateway_cannot_forge_a_directive(self):
        with self.assertRaises(c.ConfigError):
            squid_conf(ide_gateway="h\nhttp_access allow all", ide_port=SOME_IDE_PORT)

    def test_the_values_the_launcher_passes_are_accepted(self):
        text = squid_conf(
            label=LAUNCHER_LABEL, ide_gateway=IDE_GATEWAY_NAME, ide_port=SOME_IDE_PORT
        )
        self.assertIn(
            f"acl ide_host dstdomain {NO_LOOKUP_FLAG} {IDE_GATEWAY_NAME}", text
        )
        self.assertIn(f"# generated by claude-dev for {LAUNCHER_LABEL}", text)

    def test_a_token_with_spaces_or_quotes_or_no_characters_is_refused(self):
        for bad in REFUSED_TOKEN_SHAPES:
            with self.subTest(bad=bad), self.assertRaises(c.ConfigError):
                c.validate_token(bad, ANY_WHAT)


MIXED_CASE_DOMAIN = ".Example.COM"
COVERING_DOMAIN = ".example.com"
COVERED_BY_DOMAIN = ("example.com", "api.example.com", ".api.example.com")
SIBLING_OF_DOMAIN = "myexample.com"


class DomainValidation(unittest.TestCase):
    def test_hosts_and_subdomain_wildcards_pass(self):
        for entry in VALID_DOMAINS:
            self.assertEqual(c.validate_domain(entry, ANY_WHAT), entry)

    def test_urls_ports_cidrs_and_addresses_are_refused(self):
        for entry in REFUSED_DOMAIN_SHAPES:
            with self.subTest(entry=entry), self.assertRaises(c.ConfigError):
                c.validate_domain(entry, SOME_SOURCE)

    def test_a_short_hexadecimal_or_integer_address_is_refused(self):
        # The proxy refuses each as a numeric host, above the allow rule.
        for entry in SHORTHAND_ADDRESSES:
            with self.subTest(entry=entry), self.assertRaises(c.ConfigError):
                c.validate_domain(entry, SOME_SOURCE)

    def test_an_entry_is_read_in_lower_case(self):
        self.assertEqual(
            c.validate_domain(MIXED_CASE_DOMAIN, ANY_WHAT), MIXED_CASE_DOMAIN.lower()
        )

    def test_the_refusal_quotes_the_entry_and_names_the_source(self):
        entry = REFUSED_DOMAIN_SHAPES[0]
        with self.assertRaises(c.ConfigError) as cm:
            c.validate_domain(entry, SOME_SOURCE)
        self.assertIn(f"'{entry}'", str(cm.exception))
        self.assertIn(SOME_SOURCE, str(cm.exception))


class CoveredHosts(unittest.TestCase):
    def test_a_host_a_listed_domain_covers_is_dropped(self):
        for covered in COVERED_BY_DOMAIN:
            with self.subTest(covered=covered):
                self.assertEqual(
                    c.squid_hosts((covered, COVERING_DOMAIN)), (COVERING_DOMAIN,)
                )

    def test_a_name_that_only_ends_like_a_listed_domain_stays(self):
        listed = (COVERING_DOMAIN, SIBLING_OF_DOMAIN)
        self.assertEqual(c.squid_hosts(listed), listed)


class Loading(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)

    def _write(self, text):
        path = self.dir / "claude-dev.toml"
        path.write_text(text, encoding="utf-8")
        return path

    def _load(self, text):
        return c.load(self._write(text), SOME_HOME)

    def test_a_telemetry_table_is_refused_for_a_tool_without_one(self):
        path = self.dir / "t.toml"
        path.write_text('[egress]\nallow = ["a.com"]\n[telemetry]\nenabled = true\n')
        with self.assertRaises(c.ConfigError) as caught:
            c.load(path, SOME_HOME, reads_telemetry=False)
        self.assertIn("[telemetry]", str(caught.exception))
        self.assertIn(str(path), str(caught.exception))

    def test_an_unknown_table_names_only_the_tables_the_tool_reads(self):
        path = self._write("[egress]\n[llm]\n")
        with self.assertRaises(c.ConfigError) as caught:
            c.load(path, SOME_HOME, reads_telemetry=False)
        self.assertIn("[open-weight]", str(caught.exception))
        self.assertNotIn("[telemetry]", str(caught.exception))
        with self.assertRaises(c.ConfigError) as caught:
            c.load(path, SOME_HOME)
        self.assertIn("[telemetry]", str(caught.exception))

    def test_a_telemetry_table_loads_for_a_tool_that_declares_it(self):
        path = self.dir / "t.toml"
        path.write_text('[egress]\nallow = ["a.com"]\n[telemetry]\nenabled = true\n')
        self.assertTrue(c.load(path, SOME_HOME).telemetry)

    def test_defaults_apply_to_an_empty_file(self):
        cfg = self._load("")
        self.assertEqual(cfg.mode, "allow-list")
        self.assertEqual(cfg.allow, ())
        self.assertEqual(cfg.rw, ())
        self.assertEqual(cfg.ro, ())

    def test_a_full_file_round_trips(self):
        cfg = self._load(
            f'[mounts]\nrw = ["$HOME{SOME_RW}"]\nro = ["{SOME_RO}"]\n'
            f'[egress]\nmode = "open"\nallow = ["{SOME_DOMAIN}"]\n'
        )
        self.assertEqual(cfg.rw, (SOME_HOME + SOME_RW,))
        self.assertEqual(cfg.ro, (SOME_RO,))
        self.assertEqual(cfg.mode, "open")
        self.assertEqual(cfg.allow, (SOME_DOMAIN,))

    def test_home_expands_only_as_a_leading_segment(self):
        self.assertEqual(c.expand_home("$HOME", SOME_HOME), SOME_HOME)
        self.assertEqual(c.expand_home("$HOME/x", SOME_HOME), SOME_HOME + "/x")
        self.assertEqual(c.expand_home("/a/$HOME/x", SOME_HOME), "/a/$HOME/x")
        self.assertEqual(c.expand_home("$HOMEWORK", SOME_HOME), "$HOMEWORK")

    def test_an_unparseable_file_is_refused_by_name(self):
        with self.assertRaises(c.ConfigError) as cm:
            self._load("[egress\nmode = broken")
        self.assertIn("not valid TOML", str(cm.exception))

    def test_a_missing_file_is_refused_by_name(self):
        missing = self.dir / "absent.toml"
        with self.assertRaises(c.ConfigError) as cm:
            c.load(missing, SOME_HOME)
        self.assertIn(missing.name, str(cm.exception))

    def test_wrong_types_and_values_are_refused(self):
        for text in (
            '[egress]\nmode = "sometimes"\n',
            '[mounts]\nro = "not-a-list"\n',
            "[egress]\nallow = [1, 2]\n",
            'egress = "not-a-table"\n',
        ):
            with self.subTest(text=text), self.assertRaises(c.ConfigError):
                self._load(text)

    def test_a_retired_or_mistyped_key_is_refused_rather_than_ignored(self):
        # A key this version does not read must not sit in the file looking
        # like policy.
        for text, named in (
            ('[session]\ncontext = "rancher-desktop"\n', "[session]"),
            ('[egress]\nmode = "open"\nmodes = ["open"]\n', "egress.modes"),
            ('[mounts]\nrx = ["/opt"]\n', "mounts.rx"),
        ):
            with self.subTest(text=text):
                with self.assertRaises(c.ConfigError) as cm:
                    self._load(text)
                self.assertIn(named, str(cm.exception))

    def test_an_unknown_name_reaches_the_terminal_as_printable_ascii(self):
        # A quoted TOML key may carry an escape sequence.
        escape = toml_escaped(ESCAPE)
        for text, shown in (
            (f'["se{escape}ssion"]\n', "[se?ssion]"),
            (f'"se{escape}ssion" = 1\n', "'se?ssion'"),
            (f'[egress]\n"mo{escape}de" = "open"\n', "egress.mo?de"),
        ):
            with self.subTest(text=text):
                with self.assertRaises(c.ConfigError) as cm:
                    self._load(text)
                self.assertNotIn(ESCAPE, str(cm.exception))
                self.assertIn(shown, str(cm.exception))

    def test_a_mount_path_carrying_a_control_character_is_refused_by_name(self):
        # The path reaches the terminal and one line of the launcher's view.
        for key in ("rw", "ro"):
            for character in CONTROL_CHARACTERS:
                path = f"/srv/a{toml_escaped(character)}b"
                with self.subTest(key=key, character=character):
                    with self.assertRaises(c.ConfigError) as cm:
                        self._load(f'[mounts]\n{key} = ["{path}"]\n')
                    self.assertIn(f"mounts.{key}", str(cm.exception))
                    self.assertNotIn(character, str(cm.exception))

    def test_a_mount_path_that_is_not_absolute_is_refused_by_name(self):
        # Read inside the project, it could be a link a session left there.
        for path in ("docs", "~/.gitconfig", "./cache"):
            with self.subTest(path=path):
                with self.assertRaises(c.ConfigError) as cm:
                    self._load(f'[mounts]\nro = ["{path}"]\n')
                self.assertIn("starts with / or with $HOME", str(cm.exception))

    def test_a_bad_allow_entry_names_the_file(self):
        path = self._write(f'[egress]\nallow = ["{REFUSED_DOMAIN_SHAPES[0]}"]\n')
        with self.assertRaises(c.ConfigError) as cm:
            c.load(path, SOME_HOME)
        self.assertIn(str(path), str(cm.exception))

    def test_telemetry_defaults_off_when_the_table_is_absent(self):
        # A config written before the key existed keeps the posture it had.
        self.assertFalse(self._load("[egress]\n").telemetry)

    def test_an_enabled_telemetry_table_reads_true(self):
        self.assertTrue(self._load("[telemetry]\nenabled = true\n").telemetry)

    def test_a_quoted_boolean_is_refused_rather_than_read_as_truthy(self):
        for text in ('[telemetry]\nenabled = "true"\n', "[telemetry]\nenabled = 1\n"):
            with self.subTest(text=text):
                with self.assertRaises(c.ConfigError) as cm:
                    self._load(text)
                self.assertIn("telemetry.enabled", str(cm.exception))

    def test_no_ow_table_means_no_reverse_port(self):
        self.assertIsNone(self._load("[egress]\n").open_weight)

    def test_an_ow_table_defaults_to_the_host_daemon(self):
        open_weight = self._load(OW_MODELS_TOML).open_weight
        self.assertEqual(open_weight.peer, c.OW_PEER_HOST)
        self.assertEqual(open_weight.port, c.OW_DEFAULT_PORT)
        self.assertEqual(
            open_weight.models,
            (
                (SOME_OPUS_PIN, SOME_MODEL_TAG),
                (SOME_SONNET_PIN, SOME_REGISTRY_MODEL_TAG),
            ),
        )

    def test_the_root_model_defaults_to_the_first_mapping_in_file_order(self):
        text = (
            f'[open-weight]\n[open-weight.models]\n"{SOME_SONNET_PIN}" = "{SOME_REGISTRY_MODEL_TAG}"\n'
            f'"{SOME_OPUS_PIN}" = "{SOME_MODEL_TAG}"\n'
        )
        self.assertEqual(self._load(text).open_weight.model, SOME_SONNET_PIN)

    def test_an_explicit_root_model_must_be_a_mapped_name(self):
        self.assertEqual(
            self._load(
                f'[open-weight]\nmodel = "{SOME_SONNET_PIN}"\n{OW_MODELS_TOML}'
            ).open_weight.model,
            SOME_SONNET_PIN,
        )
        with self.assertRaises(c.ConfigError) as cm:
            self._load(f'[open-weight]\nmodel = "claude-fable-5-1"\n{OW_MODELS_TOML}')
        self.assertIn("open-weight.model", str(cm.exception))

    def test_a_full_ow_table_round_trips(self):
        open_weight = self._load(
            f'[open-weight]\npeer = "{SOME_LAN_PEER}"\nport = {SOME_OW_PORT + 1}\n'
            f"{OW_MODELS_TOML}"
        ).open_weight
        self.assertEqual(open_weight.peer, SOME_LAN_PEER)
        self.assertEqual(open_weight.port, SOME_OW_PORT + 1)

    def test_an_ow_table_without_a_model_map_is_refused(self):
        # Every dispatch would name a pinned model the peer does not serve.
        for text in (
            "[open-weight]\n",
            "[open-weight]\n[open-weight.models]\n",
            '[open-weight]\nmodels = "x"\n',
        ):
            with self.subTest(text=text), self.assertRaises(c.ConfigError) as cm:
                self._load(text)
            self.assertIn("models", str(cm.exception))

    def test_a_peer_that_is_not_a_host_or_address_is_refused(self):
        for peer in REFUSED_PEER_SHAPES:
            text = f'[open-weight]\npeer = "{peer}"\n{OW_MODELS_TOML}'
            with self.subTest(peer=peer), self.assertRaises(c.ConfigError):
                self._load(text)

    def test_a_peer_on_the_proxys_own_loopback_is_refused_naming_host(self):
        # The proxy resolves the peer inside its container, where nothing listens.
        for peer in LOOPBACK_PEERS:
            text = f'[open-weight]\npeer = "{peer}"\n{OW_MODELS_TOML}'
            with self.subTest(peer=peer):
                with self.assertRaises(c.ConfigError) as cm:
                    self._load(text)
                self.assertIn(f'"{c.OW_PEER_HOST}"', str(cm.exception))

    def test_an_ow_key_the_table_does_not_read_is_refused_by_name(self):
        for text, named in (
            (f'[open-weight]\npaths = ["{MESSAGES_PATH}"]\n', "open-weight.paths"),
            ("[open-weight]\ntimeout_ms = 1\n", "open-weight.timeout_ms"),
        ):
            with self.subTest(text=text):
                with self.assertRaises(c.ConfigError) as cm:
                    self._load(text + OW_MODELS_TOML)
                self.assertIn(named, str(cm.exception))

    def test_ow_port_must_be_a_plain_integer_in_range_and_not_443(self):
        # 443 is the forward port's tunnel port: a peer there would be
        # reachable with its whole API as a CONNECT tunnel.
        for text in (
            "[open-weight]\nport = 0\n",
            f"[open-weight]\nport = {PORT_ABOVE_MAX}\n",
            "[open-weight]\nport = true\n",
            '[open-weight]\nport = "11434"\n',
            f"[open-weight]\nport = {c.SSL_PORT}\n",
        ):
            with self.subTest(text=text), self.assertRaises(c.ConfigError):
                self._load(text + OW_MODELS_TOML)

    def test_a_model_name_or_tag_that_is_not_one_printable_token_is_refused(self):
        # The values reach a terminal and a command line: no control byte, no
        # whitespace, no leading dash.
        for token in REFUSED_MODEL_TOKENS:
            literal = json.dumps(token)
            for text in (
                f'[open-weight]\n[open-weight.models]\n"{SOME_OPUS_PIN}" = {literal}\n',
                f'[open-weight]\n[open-weight.models]\n{literal} = "{SOME_MODEL_TAG}"\n',
            ):
                with self.subTest(text=text), self.assertRaises(c.ConfigError):
                    self._load(text)

    def test_an_unknown_ow_key_is_refused_by_name(self):
        with self.assertRaises(c.ConfigError) as cm:
            self._load(f'[open-weight]\nhost = "x"\n{OW_MODELS_TOML}')
        self.assertIn("open-weight.host", str(cm.exception))

    def test_enabling_telemetry_allow_lists_nothing(self):
        # The allow-list alone says what the network permits; an implied
        # intake host would make the policy unreadable off the file.
        cfg = self._load(
            f'[telemetry]\nenabled = true\n[egress]\nallow = ["{SOME_DOMAIN}"]\n'
        )
        self.assertEqual(cfg.allow, (SOME_DOMAIN,))


class ShellSettings(unittest.TestCase):
    def test_scalars_emit_once_and_lists_emit_one_line_per_entry(self):
        another_rw = SOME_RW + "2"
        cfg = dataclasses.replace(a_config(), rw=(SOME_RW, another_rw))
        lines = c.shell_settings(cfg, by_length).splitlines()
        self.assertIn("EGRESS=allow-list", lines)
        self.assertIn(f"PROXY_PORT={c.PROXY_PORT}", lines)
        self.assertEqual(
            [line for line in lines if line.startswith("RW=")],
            [f"RW={SOME_RW}", f"RW={another_rw}"],
        )
        self.assertEqual(
            [line for line in lines if line.startswith("RO=")], [f"RO={SOME_RO}"]
        )
        self.assertIn("TELEMETRY=0", lines)

    def test_telemetry_reaches_the_launcher_as_one_or_zero(self):
        # The launcher's case arm accepts 0|1 and dies on anything else.
        on = dataclasses.replace(a_config(), telemetry=True)
        off = dataclasses.replace(a_config(), telemetry=False)
        self.assertIn("TELEMETRY=1", c.shell_settings(on, by_length))
        self.assertIn("TELEMETRY=0", c.shell_settings(off, by_length))

    def test_every_emitted_key_is_one_the_launcher_reads(self):
        # The launcher dies on a key it does not know; reading its case arms
        # rather than restating them keeps the two sides from drifting apart.
        cfg = dataclasses.replace(a_config(), open_weight=an_ow_config())
        emitted = {
            line.split("=", 1)[0]
            for line in c.shell_settings(cfg, by_length).splitlines()
        }
        read = launcher_read_keys()
        self.assertTrue(
            emitted <= read, f"launcher does not read: {sorted(emitted - read)}"
        )
        self.assertIn("RW", emitted)
        self.assertIn("RO", emitted)
        self.assertIn("OW_TARGET", emitted)

    def test_the_ow_lines_carry_the_peer_and_the_map(self):
        cfg = dataclasses.replace(a_config(), open_weight=an_ow_config())
        lines = c.shell_settings(cfg, by_length).splitlines()
        self.assertIn(f"OW_PEER={c.OW_PEER_HOST}", lines)
        self.assertIn(f"OW_PORT={c.OW_DEFAULT_PORT}", lines)
        self.assertIn(f"OW_PROXY_PORT={c.OW_PROXY_PORT}", lines)
        self.assertIn(f"OW_TAG={SOME_MODEL_TAG}", lines)
        self.assertIn(f"OW_TARGET={SOME_MODEL_TAG} <- {SOME_OPUS_PIN} (session)", lines)

    def test_target_lines_group_by_served_model_and_rank_the_names(self):
        # Names sharing a target list on one line, in the order the given
        # rank puts them; each distinct target is a tag line once, for the
        # preflight.
        shorter_pin, longer_pin = "model-a", "model-with-a-longer-name"
        open_weight = an_ow_config(
            models=(
                (SOME_OPUS_PIN, SOME_MODEL_TAG),
                (SOME_SONNET_PIN, SOME_REGISTRY_MODEL_TAG),
                (longer_pin, SOME_MODEL_TAG),
                (shorter_pin, SOME_MODEL_TAG),
            )
        )
        self.assertEqual(
            c.served_tags(open_weight), [SOME_MODEL_TAG, SOME_REGISTRY_MODEL_TAG]
        )
        self.assertEqual(
            c.target_lines(open_weight, by_length),
            [
                f"{SOME_MODEL_TAG} <- {shorter_pin}, {SOME_OPUS_PIN} (session), {longer_pin}",
                f"{SOME_REGISTRY_MODEL_TAG} <- {SOME_SONNET_PIN}",
            ],
        )

    def test_no_ow_table_emits_no_ow_line(self):
        self.assertNotIn("OW_", c.shell_settings(a_config(), by_length))

    def test_shell_metacharacters_stay_inert_text(self):
        # The launcher reads these lines and never evals them.
        path = "/srv/$(touch pwned);`id`;x"
        cfg = dataclasses.replace(a_config(), ro=(path,))
        self.assertIn(f"RO={path}", c.shell_settings(cfg, by_length).splitlines())

    def test_a_newline_in_a_value_is_refused(self):
        cfg = dataclasses.replace(a_config(), ro=("/a\nRW=/etc",))
        with self.assertRaises(c.ConfigError):
            c.shell_settings(cfg, by_length)


class ProjectShadowKey(unittest.TestCase):
    def test_two_paths_that_reduce_to_one_readable_name_get_different_keys(self):
        # One hostile project must not land in another project's shadow.
        dotted, dashed = "/work/my.app", "/elsewhere/my-app"
        self.assertNotEqual(c.project_shadow_key(dotted), c.project_shadow_key(dashed))

    def test_a_key_is_the_readable_name_and_a_fixed_width_hash_of_the_path(self):
        key = c.project_shadow_key("/work/my.app")
        self.assertRegex(key, r"^my-app-[0-9a-f]{16}$")
        self.assertEqual(key, c.project_shadow_key("/work/my.app"))


class ProxyPlacement(unittest.TestCase):
    """Where a proxy outside a container listens and logs."""

    def test_a_container_listens_everywhere_and_logs_to_its_output(self):
        conf = c.emit_squid_conf(a_policy())
        self.assertIn("\nhttp_port 3128\n", conf)
        self.assertIn("access_log stdio:/dev/stdout squid", conf)

    def test_a_named_address_and_folder_replace_both(self):
        policy = dataclasses.replace(
            a_policy(), listen="127.0.0.1", log_dir="/var/log/squid"
        )
        conf = c.emit_squid_conf(policy)
        self.assertIn("\nhttp_port 127.0.0.1:3128\n", conf)
        self.assertIn("access_log stdio:/var/log/squid/access.log squid", conf)
        self.assertNotIn("/dev/stdout", conf)

    def test_a_value_that_would_add_a_directive_is_refused(self):
        for field, value in (
            ("listen", "127.0.0.1\nhttp_access allow all"),
            ("listen", "localhost"),
            ("log_dir", "/var/log\nhttp_access allow all"),
            ("log_dir", "/var/log squid"),
        ):
            with self.subTest(field=field, value=value):
                policy = dataclasses.replace(a_policy(), **{field: value})
                with self.assertRaises((c.ConfigError, ValueError)):
                    c.emit_squid_conf(policy)


if __name__ == "__main__":
    unittest.main()
