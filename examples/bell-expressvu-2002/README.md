# Bell ExpressVu Limited Partnership v. Rex, 2002 SCC 42

This example is a litmus test. The Rizzo machinery (context
bundles, canons, precedent graphs) was first built around
one case; this second case runs on declared data only. The
readings are a registry file (rules/readings/bell-expressvu.json),
the context and the precedent graph are data in this
directory (bell_data.py), and no Bell ExpressVu name or
condition appears in the semantica package's kernel,
context, authority, or canon code. A test enforces that.

The dispute: the Radiocommunication Act, s. 9(1)(c) makes
it an offence to decode an encrypted subscription signal
without "authorization from a lawful distributor".
Grey-market dealers sold subscriptions to US direct-to-home
satellite services into Canada. The British Columbia Court
of Appeal read "lawful distributor" broadly, covering a
distributor lawfully licensed where it operates. The
Supreme Court of Canada read the phrase inside the Canadian
broadcasting scheme: a lawful distributor is a distributor
authorized under that scheme, and US-licensed grey-market
distribution is not.

`run_bell.py` shows the four stages:

1. **Bare text.** AMBIGUOUS. The readings divide exactly on
   the grey-market world: a foreign US-licensed distributor
   of a foreign DTH signal.
2. **2001.** AMBIGUOUS. The Court of Appeal precedent is
   active, but the graph's highest tier has not ruled, and
   the declared closing rule selects nothing.
3. **Scheme and canon.** The context bundle carries the
   scheme material (the s. 2 definition's content and the
   Broadcasting Act scheme) and a declared scheme scope:
   distributor_license = canadian_crtc_licensed.
   Canon-Statutory-Scheme rejects the broad reading, which
   covers worlds outside that scope, leaving the scheme
   reading as the one survivor: VERIFIED.
4. **2002 and after.** The Supreme Court precedent (April
   26, 2002) selects the scheme reading: VERIFIED. The broad
   reading is REFUTED at the grey-market world.

Honesty notes, same as the Rizzo example: the scheme
siblings are structured excerpts stating the definitional
and scheme content the case turned on; they are not
verbatim quotes of the sections. The primary section is the
disputed phrase. The precedent dates are the declared ones:
the Court of Appeal ruling carried from September 1, 2000,
and the Supreme Court judgment of April 26, 2002.
