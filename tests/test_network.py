"""Rate-limit identity must not be controlled by an untrusted forwarding header."""
import unittest

from src.network import client_ip


class TrustedProxyIpTest(unittest.TestCase):
    def test_untrusted_peer_cannot_spoof_forwarded_for(self):
        self.assertEqual(
            client_ip("203.0.113.8", "198.51.100.99", []),
            "203.0.113.8",
        )

    def test_trusted_proxy_chain_uses_nearest_untrusted_address(self):
        self.assertEqual(
            client_ip(
                "10.0.0.3",
                "198.51.100.200, 203.0.113.18, 10.0.0.2",
                ["10.0.0.0/8"],
            ),
            "203.0.113.18",
        )

    def test_malformed_forwarded_chain_falls_back_to_socket_peer(self):
        self.assertEqual(
            client_ip("10.0.0.3", "spoofed, 203.0.113.18", ["10.0.0.0/8"]),
            "10.0.0.3",
        )

    def test_invalid_trust_cidr_does_not_enable_forwarded_for(self):
        self.assertEqual(
            client_ip("203.0.113.8", "198.51.100.99", ["not-a-network"]),
            "203.0.113.8",
        )


if __name__ == "__main__":
    unittest.main()
