import assert from "node:assert/strict";
import test from "node:test";
import { buildPictureDescriptor, buildPostPictureDescriptor } from "../../runtime/interactions/responsive-image.mjs";

test("Picture selects WebP, emits the matching MIME type and preserves source defaults", () => {
  assert.deepEqual(buildPictureDescriptor({ webpSrc: "/a.webp", jpgSrc: "/a.jpg", webpSupported: true }), {
    pictureClass: "",
    sources: [{ media: "(max-width: 1220px)", srcSet: "/a.webp", type: "image/webp" }],
    image: {
      src: "/a.webp", format: "webp", type: "image/webp", alt: "", width: 640, height: 360,
      loading: "lazy", className: "w-100", style: {},
    },
  });
});

test("Picture falls back to JPEG and preserves eager loading, classes, dimensions and background", () => {
  const result = buildPictureDescriptor({
    alt: "A photo", imgBackgroundColor: "#eee", webpSrc: "/a.webp", jpgSrc: "/a.jpg",
    width: 800, height: 450, imgClass: "hero-image", pictureClass: "hero-picture", isEager: true, webpSupported: false,
  });
  assert.equal(result.pictureClass, "hero-picture");
  assert.deepEqual(result.sources, [{ media: "(max-width: 1220px)", srcSet: "/a.jpg", type: "image/jpeg" }]);
  assert.deepEqual(result.image, {
    src: "/a.jpg", format: "jpeg", type: "image/jpeg", alt: "A photo", width: 800, height: 450,
    loading: "eager", className: "hero-image", style: { backgroundColor: "#eee" },
  });
});


test("Picture preserves the source component's initial WebP-supported state by default", () => {
  const result = buildPictureDescriptor({ webpSrc: "/initial.webp", jpgSrc: "/fallback.jpg" });
  assert.equal(result.image.src, "/initial.webp");
  assert.equal(result.image.type, "image/webp");
});

test("Picture returns null when neither format has a usable source", () => {
  assert.equal(buildPictureDescriptor({ webpSrc: " ", jpgSrc: null, webpSupported: true }), null);
});

test("PostPicture uses a square WebP source for mobile and horizontal WebP as the image fallback", () => {
  const result = buildPostPictureDescriptor({
    post: {
      title: "Post title",
      it: { alt: "Custom alt", bc: "#ddd" },
      hs: { s0: "/horizontal.jpg", s1: "/horizontal.webp" },
      ss: { s0: "/square.jpg", s1: "/square.webp" },
    },
    imgClass: "post-image",
    webpSupported: true,
  });
  assert.deepEqual(result.sources, [{ media: "(max-width: 460px)", srcSet: "/square.webp", type: "image/webp", width: 640, height: 640,
  }]);
  assert.deepEqual(result.image, {
    src: "/horizontal.webp", format: "webp", type: "image/webp", alt: "Custom alt", width: 640,
    height: 360, loading: "lazy", className: "post-image", style: { backgroundColor: "#ddd" },
  });
});

test("PostPicture falls back to JPEG independently for horizontal and square renditions", () => {
  const result = buildPostPictureDescriptor({
    post: {
      title: "Fallback title",
      it: { alt: "", bc: "" },
      hs: { s0: "/horizontal.jpg", s1: "" },
      ss: { s0: "/square.jpg", s1: "/square.webp" },
    },
    webpSupported: true,
  });
  assert.equal(result.image.src, "/horizontal.jpg");
  assert.equal(result.image.type, "image/jpeg");
  assert.equal(result.image.alt, "Fallback title");
  assert.deepEqual(result.sources, [{
    media: "(max-width: 460px)", srcSet: "/square.webp", type: "image/webp", width: 640, height: 640,
  }]);
});

test("PostPicture emits no mobile source when square renditions are missing", () => {
  const result = buildPostPictureDescriptor({ post: { title: "Title", hs: { s0: "/h.jpg" } } });
  assert.deepEqual(result.sources, []);
  assert.equal(result.image.src, "/h.jpg");
});

test("PostPicture returns null without a horizontal rendition even when square assets exist", () => {
  assert.equal(buildPostPictureDescriptor({ post: { ss: { s0: "/square.jpg" } } }), null);
});
