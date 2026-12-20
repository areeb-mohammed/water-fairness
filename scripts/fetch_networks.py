"""Fetch the networks listed in data/networks.toml."""

import argparse

from wf.networks import network_names, network_path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", nargs="*", metavar="NETWORK")
    args = parser.parse_args()
    for name in args.network or network_names():
        print(network_path(name))
