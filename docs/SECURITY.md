# Security Notes

`mkp224o` generates real Tor hidden-service private keys. The file named
`hs_ed25519_secret_key` is the authority for the generated `.onion` address.

Do not commit:

```text
hs_ed25519_secret_key
workspace/
out/
results/
*.env
*.secret
*.token
```

Recommended cleanup after a successful cloud search:

```bash
chmod -R go-rwx /workspace/out
tar -czf /workspace/vanity-onion-keybundle.tar.gz -C /workspace out
chmod 600 /workspace/vanity-onion-keybundle.tar.gz
```

Move the archive to trusted storage, then delete the cloud pod if the address is
valuable. For high-trust or brand-critical onion addresses, cloud generation is
not ideal because the private key exists on rented infrastructure.
