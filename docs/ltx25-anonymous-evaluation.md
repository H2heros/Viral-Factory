# LTX-2.5 anonymous hosted-engine evaluation

## Implementation status

The browser-side adapter now exists at frontend/assets/ltx.js. It connects directly to the official public Space Lightricks/LTX-2.5 using @gradio/client from jsDelivr and calls the verified /run endpoint. The payload follows the public static demo's API shape. No HF token is sent or stored. The selected engine is available in the studio as LTX-2.5 · GPU public gratuit.

The adapter currently requests text-to-video only, using the public Space's fast convolutional decoder, no input image, and a short 3-second request. It displays the returned video URL and stores a small local history entry in the browser. The LongCat path remains unchanged.

## Quota and availability

The official Space source decorates generation with @spaces.GPU(..., size="xlarge"). Hugging Face documents 2 minutes/day for unauthenticated visitors and a 2× quota cost for xlarge. Therefore anonymous generation is extremely limited; the 3-second 512×896 request is a conservative attempt, not a guarantee that a request will fit or that a GPU will be available. The public queue can reject requests.

There is no automatic paid fallback. Viral Factory does not collect or store a Hugging Face token. A failed quota/queue request must be retried after availability/quota returns; the app must never silently switch to a paid provider.

## Privacy and licensing

Prompts are sent from the browser directly to the third-party Lightricks Hugging Face Space. Do not submit confidential prompts or personal data. Video files are returned through the provider's file URL and may be temporary. This route is not a private local inference path.

The model repository declares the LTX-2.x Community License Agreement. Review its terms before commercial use. Public demo access is not a grant to rehost or redistribute model weights.

## Acceptance test still required

Before calling this engine production-ready, run a real generation from the Viral Factory PWA and from the Android debug build, then verify:
1. Anonymous Client.connect("Lightricks/LTX-2.5") succeeds without a cookie or token.
2. client.predict("/run", payload) returns a video object with a usable URL.
3. The video plays in the app and can be saved to the device.
4. Quota exhaustion, no-GPU, network interruption, and provider errors are shown without creating a fake result.
5. The public provider receives only the data disclosed to the user.

A source-code/API-shape review is not the same as a successful end-to-end video-generation test.
