# Security policy

## The security property that matters here

Semantica's core claim is that a certificate cannot be made to say
VERIFIED for a claim that does not follow from its declared source,
evidence, domain and assumptions. A way to forge, tamper with, or
mis-verify a certificate is a security vulnerability in this project,
even if no conventional exploit is involved.

Examples of reportable issues:

- A certificate that `semantica verify` accepts but should reject.
- A counterexample the kernel produces that does not actually
  distinguish the two representations.
- A source the grounding layer reads as a partial meaning instead of
  returning UNSUPPORTED.
- Any crash or hang in verification on a malformed certificate.

## Reporting

Report privately through GitHub: the repository's Security tab, then
"Report a vulnerability". Include the source text, the model, the
certificate file, and the command you ran.

We aim to acknowledge a report within 3 business days and to publish a
fix or a written assessment within 30 days.

## Supported versions

Only the latest release on the main branch is supported. Verification
results are reproducible across versions for a given certificate:
`semantica verify` states plainly when it does not follow.
