import { selectImageSource } from "./image-format.mjs";

const DEFAULT_IMAGE_CLASS = "w-100";
const PICTURE_MEDIA = "(max-width: 1220px)";
const POST_SQUARE_MEDIA = "(max-width: 460px)";

function imageStyle(backgroundColor) {
  return backgroundColor ? { backgroundColor } : {};
}

function imageAlt(value) {
  return typeof value === "string" ? value : "";
}

export function buildPictureDescriptor({
  alt,
  imgBackgroundColor,
  webpSrc,
  jpgSrc,
  width,
  height,
  imgClass,
  pictureClass,
  isEager = false,
  webpSupported = true,
} = {}) {
  const selected = selectImageSource({ webpSrc, jpgSrc, webpSupported });
  if (!selected) return null;

  return {
    pictureClass: pictureClass || "",
    sources: [{ media: PICTURE_MEDIA, srcSet: selected.src, type: selected.type }],
    image: {
      src: selected.src,
      format: selected.format,
      type: selected.type,
      alt: imageAlt(alt),
      width: width || 640,
      height: height || 360,
      loading: isEager ? "eager" : "lazy",
      className: imgClass || DEFAULT_IMAGE_CLASS,
      style: imageStyle(imgBackgroundColor),
    },
  };
}

export function buildPostPictureDescriptor({ post, imgClass, webpSupported = true } = {}) {
  const horizontal = selectImageSource({
    webpSrc: post?.hs?.s1,
    jpgSrc: post?.hs?.s0,
    webpSupported,
  });
  // The source component renders nothing unless a horizontal rendition exists.
  if (!horizontal) return null;

  const square = selectImageSource({
    webpSrc: post?.ss?.s1,
    jpgSrc: post?.ss?.s0,
    webpSupported,
  });
  const alt = post?.it?.alt ? post.it.alt : post?.title;

  return {
    sources: square ? [{
      media: POST_SQUARE_MEDIA,
      srcSet: square.src,
      type: square.type,
      width: 640,
      height: 640,
    }] : [],
    image: {
      src: horizontal.src,
      format: horizontal.format,
      type: horizontal.type,
      alt: imageAlt(alt),
      width: 640,
      height: 360,
      loading: "lazy",
      className: imgClass || DEFAULT_IMAGE_CLASS,
      style: imageStyle(post?.it?.bc),
    },
  };
}
