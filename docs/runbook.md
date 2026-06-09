# subscope runbook (starter)

## Owners

- Primary owner: Security Automation Team
- Secondary owner: Platform/Infra Team

## Critical alert: all selected tools failed

### Signal
- `status=failure` in `stats.json`
- `tools_succeeded` is empty

### Immediate checks
1. Confirm binaries are present:
   - `which subfinder`
   - `which assetfinder`
   - `which amass`
2. Check PATH in active shell profile.
3. Re-run with debug:
   - `python -m subscope --domain <domain> --debug --json`
4. Review stderr snippets in warning logs.

### Likely causes
- Missing tools / broken PATH
- Network/DNS restrictions
- Tool-specific runtime errors

### Resolution
- Install missing tools
- Fix shell PATH
- Validate connectivity and DNS
- Retry run and confirm `status` is `success` or `partial`
