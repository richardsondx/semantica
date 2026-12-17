# Semantica Rule Interpreter

This separate Vercel application imports the deterministic reader from the GitHub Pages tools. The worked examples, scenario tests and Lean exports run locally. Select **Interpret with OpenAI** to request proposals from GPT-4.1 mini. Review the translation before testing. The model can omit conditions or misread intent even when every rule parses.

## Key handling

Use a restricted OpenAI project key and a trusted browser. Saving submits the key over HTTPS to the Semantica server. The server returns an AES-256-GCM encrypted, host-bound Secure HttpOnly SameSite=Strict cookie. Browser sessions are capped at 12 hours or you can opt into seven days. The server uses a production-only secret to decrypt the cookie and authenticate requests. Anyone with access to the browser session can spend your quota. Forgetting clears the current cookie. Revoke at OpenAI if a key may have been compromised. Keys on different hostnames are separate.

The application has no user database or application logging of keys or text. Requests set store=false. Hosting and OpenAI data processing policies still apply. Do not submit sensitive information. Shared URL fragments contain the accepted rules and selected facts in readable encoded form. No AI request runs when opening a link.

## Deploy from this folder

Run `node build.mjs && node test.mjs` and deploy the generated `dist` directory with Vercel. Configure COOKIE_SECRET as a sensitive production variable containing 32 random bytes encoded as 64 hex characters. Rotating it invalidates all cookies. Review the production hostname allowlist in api/session.mjs for other deployments. Keep the server secret out of the public folder. The tests use simulated responses and incur no API charges.
