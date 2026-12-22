import assert from "node:assert/strict";
import test from "node:test";
import {
  NO_WEBP_SUPPORTED_CLASS,
  applyWebpSupportClass,
  detectWebpSupport,
  selectImageSource,
  selectPostImageSource,
} from "../../runtime/interactions/image-format.mjs";

function fakeDocument(dataUrl) {
  const classes = new Set();
  return {
    body: {
      classList: {
        add(value) { classes.add(value); },
        remove(value) { classes.delete(value); },
        contains(value) { return classes.has(value); },
      },
    },
    createElement(name) {
      assert.equal(name, "canvas");
      return { toDataURL: (type) => {
        assert.equal(type, "image/webp");
        if (dataUrl instanceof Error) throw dataUrl;
        return dataUrl;
      } };
    },
    classes,
  };
}

test("WebP detection recognizes a WebP data URL", async () => {
  assert.equal(await detectWebpSupport({ document: fakeDocument("data:image/webp;base64,AAAA") }), true);
});

test("WebP detection rejects PNG fallback, missing canvas and canvas errors", async () => {
  assert.equal(await detectWebpSupport({ document: fakeDocument("data:image/png;base64,AAAA") }), false);
  assert.equal(await detectWebpSupport({ document: { createElement: () => ({}) } }), false);
  assert.equal(await detectWebpSupport({ document: fakeDocument(new Error("canvas unavailable")) }), false);
  assert.equal(await detectWebpSupport({ document: null }), false);
});

test("root class is added for unsupported browsers and removed for supported browsers", async () => {
  const document = fakeDocument("data:image/png;base64,AAAA");
  let result = await applyWebpSupportClass({ document });
  assert.deepEqual(result, { supported: false, applied: true });
  assert.equal(document.body.classList.contains(NO_WEBP_SUPPORTED_CLASS), true);

  result = await applyWebpSupportClass({ document, detector: async () => true });
  assert.deepEqual(result, { supported: true, applied: true });
  assert.equal(document.body.classList.contains(NO_WEBP_SUPPORTED_CLASS), false);
});

test("detection failures fail closed and missing DOM is a no-op", async () => {
  const document = fakeDocument("data:image/webp;base64,AAAA");
  const result = await applyWebpSupportClass({ document, detector: async () => { throw new Error("failed"); } });
  assert.equal(result.supported, false);
  assert.equal(document.body.classList.contains(NO_WEBP_SUPPORTED_CLASS), true);
  assert.deepEqual(await applyWebpSupportClass({ document: null }), { supported: false, applied: false });
});

test("image source prefers WebP only when supported and always keeps JPEG fallback", () => {
  assert.deepEqual(selectImageSource({ webpSrc: "/a.webp", jpgSrc: "/a.jpg", webpSupported: true }), {
    src: "/a.webp", format: "webp", type: "image/webp",
  });
  assert.deepEqual(selectImageSource({ webpSrc: "/a.webp", jpgSrc: "/a.jpg", webpSupported: false }), {
    src: "/a.jpg", format: "jpeg", type: "image/jpeg",
  });
  assert.deepEqual(selectImageSource({ webpSrc: "/a.webp", jpgSrc: null, webpSupported: false }), null);
  assert.deepEqual(selectImageSource({ webpSrc: null, jpgSrc: "/a.jpg", webpSupported: true }), {
    src: "/a.jpg", format: "jpeg", type: "image/jpeg",
  });
});

test("post images use square renditions through 460px and horizontal renditions above it", () => {
  const common = {
    horizontalJpg: "/horizontal.jpg",
    horizontalWebp: "/horizontal.webp",
    squareJpg: "/square.jpg",
    squareWebp: "/square.webp",
    webpSupported: true,
  };
  assert.deepEqual(selectPostImageSource({ ...common, viewportWidth: 460 }), {
    src: "/square.webp", format: "webp", type: "image/webp", width: 640, height: 640,
  });
  assert.deepEqual(selectPostImageSource({ ...common, viewportWidth: 461 }), {
    src: "/horizontal.webp", format: "webp", type: "image/webp", width: 640, height: 360,
  });
  assert.deepEqual(selectPostImageSource({ ...common, viewportWidth: 400, webpSupported: false }), {
    src: "/square.jpg", format: "jpeg", type: "image/jpeg", width: 640, height: 640,
  });
});

test("post images fall back to horizontal JPEG and reject records without a horizontal rendition", () => {
  assert.deepEqual(selectPostImageSource({
    horizontalJpg: "/horizontal.jpg", horizontalWebp: "/horizontal.webp",
    squareJpg: null, squareWebp: null, webpSupported: false, viewportWidth: 400,
  }), { src: "/horizontal.jpg", format: "jpeg", type: "image/jpeg", width: 640, height: 360 });
  assert.equal(selectPostImageSource({ squareJpg: "/square.jpg", viewportWidth: 400 }), null);
});
