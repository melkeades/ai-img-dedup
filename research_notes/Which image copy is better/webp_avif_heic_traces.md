# Deterministic detection and measurement of lossy WebP (VP8), AVIF (AV1) and HEIC (HEVC) compression

Checked 2026-12-26. "Cited Findings" are things read in the source itself unless marked "abstract only". "Inferences" are the researcher's own reasoning. No detection code was written or run, and **none of the commands below were executed**: they were checked against tool source code and documentation only.

Terms: **quantiser** = the setting that decides how coarsely the codec rounds its numbers (higher = more loss). VP8 calls it base Q (0-127), AV1 `base_q_idx` (0-255), HEVC QP (0-51 for 8-bit).

**Bottom line**
1. While the file is still WebP/AVIF/HEIC, exact facts can be read from it (lossy or not, chroma format, bit depth, quantiser). Reliable as facts, weak as a quality score.
2. After re-saving as PNG/BMP/JPG, no published, validated, training-free detector was found for WebP or AVIF still images. For HEIC there is one relevant deterministic signal (re-encode at every QP and look for the setting that changes least). It was published for detecting double compression, not for ranking copies, and it was near chance at high quality.
3. The only published study that names the codec from pixels across WebP, AVIF and HEIC uses a trained network, and it has no "never compressed" class.
4. For two aligned copies, direct comparison of the copies is better supported by reasoning than any codec-specific trace, but no paper was found that validates it for these codecs.

---

## 1. What can be read exactly from the file, and with which tools?

### Takeaway
Everything asked for is readable from headers, but Pillow and pillow-heif do not expose the quantiser. WebP is the easiest (a small header, or `webpinfo.exe`). FFmpeg's `trace_headers` covers AVIF and HEIC. The single "base" number in each format can be misleading, because modern encoders change the quantiser block by block.

### Cited Findings

**WebP**
- The container names the codec: chunk `VP8 ` (with a space) is lossy, `VP8L` is lossless — [RFC 9649, simple file formats](https://www.rfc-editor.org/rfc/rfc9649.txt). libwebp's `WebPGetFeatures` returns `format`: 0 = undefined/mixed, 1 = lossy, 2 = lossless — [libwebp decode.h, `WebPBitstreamFeatures`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/webp/decode.h).
- `webpinfo -bitstream_info file.webp` prints, for lossy: `Color space`, `Use segment`, `Absolute delta`, `Quantizer: a b c d` (four segments), `Filter strength: a b c d`, `Prob segment`, `Simple filter`, `Level`, `Sharpness`, `Base Q`, and `DQ Y1 DC / Y2 DC / Y2 AC / UV DC / UV AC`. For alpha it prints `Compression`, `Filter`, `Pre-processing` — [webpinfo.c, `ParseLossySegmentHeader`, `ParseLossyHeader`, `ParseAlphaHeader`](https://raw.githubusercontent.com/webmproject/libwebp/main/examples/webpinfo.c).
- **Base Q alone is a trap.** libwebp uses up to 4 segments by default ([cwebp docs, `-segments`, default 4](https://raw.githubusercontent.com/webmproject/libwebp/main/doc/tools.md)). Its source says the base value is "purely indicative in the bitstream (except for the 1-segment case)" and is just a copy of segment 0 — [quant_enc.c, `VP8SetSegmentParams`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/quant_enc.c). libwebp always writes segment values as absolute — [syntax_enc.c, `PutSegmentHeader`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/syntax_enc.c).
- The spec contradicts itself on the absolute/delta flag: section 9.3 says 0 = absolute, 1 = delta; section 19.2 says 1 = absolute, 0 = delta — [RFC 6386](https://www.rfc-editor.org/rfc/rfc6386.txt). libwebp follows 19.2 (previous bullet).
- Lossy WebP is always 8-bit YUV 4:2:0 — [Google WebP FAQ](https://developers.google.com/speed/webp/faq). So no chroma or bit-depth reading is needed.
- VP8 rounding steps run from 4 to 284 for luma AC (index 0-127), from 4 to 157 for luma DC — [RFC 6386, section 14.1 tables](https://www.rfc-editor.org/rfc/rfc6386.txt). So even index 0 still rounds (inference: the best lossy WebP is not lossless).
- **Near-lossless has no flag among the header fields webpinfo prints for VP8L** (width, height, alpha, version, transforms) — [webpinfo.c, lossless header parsing](https://raw.githubusercontent.com/webmproject/libwebp/main/examples/webpinfo.c). It is done before or during VP8L encoding.
- Near-lossless strength maps to dropped bits: 100 → 0, 80-99 → 1, 60-79 → 2, 40-59 → 3, 20-39 → 4, 0-19 → 5 — [libwebp lossless_common.h, `VP8LNearLosslessBits`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/dsp/lossless_common.h).
- Quality 0-100 is converted to the quantiser by a formula that also depends on image content ("susceptibility" per segment) and on `-sns` and `-jpeg_like` — [quant_enc.c, `QualityToCompression`, `VP8SetSegmentParams`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/quant_enc.c).
- An existing header-only reader, `zenwebp::detect::probe`, returns `quality_estimate`, `quantizer_index`, `has_segment_quant`, `filter_level`, `sharpness_level`; it states the estimate is exact only for libwebp/zenwebp files — [zenwebp detect.rs](https://docs.rs/crate/zenwebp/0.4.5/source/src/detect.rs). It is Rust and [AGPL-3.0](https://github.com/imazen/zenwebp). It uses the base value, so it inherits the trap above.

**AVIF**
- `avifdec --info file.avif` prints resolution, bit depth, pixel format (4:2:0 / 4:2:2 / 4:4:4 / 4:0:0), alpha, range, colour primaries / transfer / matrix, ICC/XMP/Exif, transformations, progressive state, light level and gain map. **It does not print any quantiser** — [avifutil.c, print lines 78-198](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/apps/shared/avifutil.c).
- `base_q_idx` is an 8-bit field in the frame header, with separate offsets for luma DC and chroma — [AV1 spec, quantization params syntax and semantics](https://raw.githubusercontent.com/AOMediaCodec/av1-spec/master/07.bitstream.semantics.md).
- Lossless is defined, not guessed: a segment is lossless when its quantiser index and all the offsets are 0; `CodedLossless` is 1 when all segments are — [AV1 spec, uncompressed header syntax](https://raw.githubusercontent.com/AOMediaCodec/av1-spec/master/06.bitstream.syntax.md).
- Codec-lossless is not the same as RGB-lossless: `avifenc --lossless` insists on 4:4:4, full range, and an identity or YCgCo-R matrix — [avifenc.c, lossless checks near line 2113](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/apps/avifenc.c).
- dav1d (C library) exposes the exact fields in `Dav1dFrameHeader`: `quant.yac` (= base index), `ydc_delta`, `udc_delta`…, `qm`, `segmentation.qidx[]`, `segmentation.lossless[]`, `all_lossless`, `film_grain` — [dav1d headers.h](https://code.videolan.org/videolan/dav1d/-/raw/master/include/dav1d/headers.h). Every decoded picture carries `frame_hdr` and `seq_hdr` — [dav1d picture.h](https://code.videolan.org/videolan/dav1d/-/raw/master/include/dav1d/picture.h).
- `zenavif-parse` (Rust, MPL-2.0) returns `base_q_idx`, `lossless`, `bit_depth`, `chroma_subsampling` without decoding — [docs.rs AV1Metadata](https://docs.rs/zenavif-parse/0.5.0/zenavif_parse/struct.AV1Metadata.html).

**HEIC**
- `heif-info file.heic` prints brands, size, tiles, colourspace and chroma, bit depth, colour profile, alpha/depth, transformations. **No QP** — [heif_info.cc](https://raw.githubusercontent.com/strukturag/libheif/master/examples/heif_info.cc).
- HEVC slice QP is built from `init_qp_minus26` (picture header) plus `slice_qp_delta`; `cu_qp_delta_enabled_flag` says whether blocks may differ; lossless blocks need `transquant_bypass_enabled_flag`; format is in `chroma_format_idc` and `bit_depth_luma_minus8` — [FFmpeg cbs_h265 syntax template](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavcodec/cbs_h265_syntax_template.c).
- libde265 stores QP per block (`get_QPY`) but only in its internal C++ header — [libde265 image.h](https://raw.githubusercontent.com/strukturag/libde265/master/libde265/image.h). No QP function is in the public C header — [de265.h](https://raw.githubusercontent.com/strukturag/libde265/master/libde265/de265.h).
- x265 can write a text tag with version and all options (`crf=`, `qp=`, `sao`, …) — [x265 encoder.cpp, `bEmitInfoSEI`](https://raw.githubusercontent.com/videolan/x265/master/source/encoder/encoder.cpp). **libheif switches it off** (`param_parse(param, "info", "0")`) — [encoder_x265.cc](https://raw.githubusercontent.com/strukturag/libheif/master/libheif/plugins/encoder_x265.cc). So it will be missing from pillow-heif and other libheif output.

**FFmpeg `trace_headers` (AVIF, HEIC)**
- It logs every header field above block level. Documented for AV1, H.264, H.265, JPEG, MPEG-2, VP9 — [FFmpeg bitstream filter docs](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/doc/bitstream_filters.texi). Current source also registers VP8 — [cbs.c](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavcodec/cbs.c).
- HEIF/AVIF still and tiled still support is listed under version 7.0; "ffmpeg CLI tiled HEIF support" under 8.1 — [FFmpeg Changelog](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/Changelog).
- Expected command (untested): `ffmpeg -hide_banner -i in.avif -c copy -bsf:v trace_headers -f null -`. Look for `base_q_idx`, `using_qmatrix`, `segmentation_enabled`, `delta_q_present`, `subsampling_x`, `high_bitdepth`, `apply_grain` (AVIF), or `init_qp_minus26`, `slice_qp_delta`, `cu_qp_delta_enabled_flag`, `chroma_format_idc` (HEIC). Field names from [AV1](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavcodec/cbs_av1_syntax_template.c) and [H.265](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavcodec/cbs_h265_syntax_template.c) templates.
- Block-level quantiser export (`venc_params`) exists only for H.264 and VP9, not HEVC, AV1 or VP8. AV1 film grain parameters can be exported — [FFmpeg codecs docs](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/doc/codecs.texi).

**From Python on Windows**

| Tool | What it gives here | Licence | Windows / Python |
|---|---|---|---|
| libwebp `webpinfo` | all VP8 header values | [BSD-style](https://raw.githubusercontent.com/webmproject/libwebp/main/COPYING) | official [Windows zip, 1.6.0](https://storage.googleapis.com/downloads.webmproject.org/releases/webp/index.html); run as a subprocess |
| Pillow | pixels, ICC, Exif; no lossy/lossless flag, chroma format or quantiser in `info`; AVIF always decoded to 8-bit | MIT-CMU | [docs](https://raw.githubusercontent.com/python-pillow/Pillow/main/docs/handbook/image-file-formats.rst) |
| pillow-heif 1.9.0 | pixels, 8/10/12-bit decode; no QP | [BSD-3-Clause](https://pypi.org/project/pillow-heif/) (wrapped libheif is LGPL) | [readme](https://raw.githubusercontent.com/bigcat88/pillow_heif/master/README.md) |
| PyAV 19.1.0 | FFmpeg from Python, has [`BitStreamFilterContext`](https://raw.githubusercontent.com/PyAV-Org/PyAV/main/av/bitstream.pyi) | [BSD-3-Clause](https://pypi.org/project/av/) (FFmpeg itself LGPL/GPL by build) | win_amd64 wheels |
| dav1d | exact AV1 header fields | [BSD-2-style](https://code.videolan.org/videolan/dav1d/-/raw/master/COPYING) | C API, needs a binding |
| libheif / libde265 | HEIC decode, properties | [LGPL](https://raw.githubusercontent.com/strukturag/libheif/master/README.md) | C API |

### Inferences
- A tiny WebP header reader is feasible without a decoder. `webpinfo` reads this header as plain bits although VP8 uses arithmetic coding. Working through the RFC's decoder arithmetic: once the first bit (`color_space`) is 0, every 50/50-probability bit equals the raw bit, so the shortcut is exact up to and including the quantiser fields. If `Color space` prints 1, do not trust the output.
- For WebP, take the four segment values, not `Base Q`. `Prob segment` gives the coded probabilities for choosing segments, so an approximate share-weighted average is possible; the exact share needs the block map decoded.
- For HEIC, slice QP = 26 + `init_qp_minus26` + `slice_qp_delta`. iPhone-style files are split into tiles, so every tile must be read.
- Alpha is a separate coded image in AVIF/HEIC and a separate `ALPH` chunk in WebP. Read the colour image, not the alpha.
- `trace_headers` writes to FFmpeg's log, so using it through PyAV means capturing log text. Parsing the few needed bits directly may be cleaner.

### Gaps
- Commands not executed; exact log wording may differ by build. The FFmpeg version that added VP8 tracing was not established. FFmpeg's WebP path was not confirmed to feed the inner VP8 data to `trace_headers`; assume it does not.
- No reliable AVIF encoder tag was found in libavif's writer (only a partial read of `write.c`).
- pillow-heif: whether the original chroma format is exposed was not confirmed.

---

## 2. Do these numbers rank files, within one codec and across codecs?

### Takeaway
Within one codec, one encoder and one source picture, a lower quantiser normally means less loss. It stops being dependable once encoder, version, tuning or chroma format differ. No validated cross-codec mapping was found, and the evidence is against using one. The number also says nothing about damage done before this encode.

### Cited Findings
- **Same setting, different result.** The CID22 study (22,153 images from 250 originals; 1.4 million opinions) measured the spread of human scores at a fixed encoder setting. High-quality settings are consistent; "at lower quality settings, consistency decreases for all encoders", with JPEG XL more consistent than AVIF and WebP — [CID22 paper, "Encoder consistency", Figure 3](https://cloudinary-marketing-res.cloudinary.com/image/upload/v1682076683/CID22.pdf). This is spread across different pictures, so it argues against absolute thresholds more than against comparing two encodes of one picture.
- **Same quality number, different quantiser, inside one library.** libavif has two quality-to-quantiser tables. Quality 60 gives quantiser 30 with the newer "iq" tuning, but `((100-60)*63+50)/100` = 25 with the older formula. libavif uses "iq" by default for still images from libaom 3.13.0 — [codec_aom.c, `tuneIqQualityToQuantizer`, `aomQualityToQuantizer`](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/src/codec_aom.c). The same comment claims similar-to-better quality despite the higher quantiser. This is the developers' own statement, not an independent test, but it means **a higher AV1 quantiser does not always mean a worse picture.**
- That "iq" tuning also turns on quantiser matrices, per-block quantiser changes ("Variance Boost"), chroma quantiser offsets, and an adaptive clean-up filter — [libaom av1_cx_iface.c, `handle_tuning`](https://aomedia.googlesource.com/aom/+/refs/heads/main/av1/av1_cx_iface.c). So `base_q_idx` no longer describes each block.
- libheif drives x265 by constant quality (`crf = (100 - quality) / 2`) with adaptive quantisation on (`aq-mode=1`), so QP varies by block — [encoder_x265.cc](https://raw.githubusercontent.com/strukturag/libheif/master/libheif/plugins/encoder_x265.cc). x265 also offsets QP by slice type; the HEIF researchers had to set `ipratio=1.0` so that the requested QP was really used — [Furushita et al. 2024, section 5.1](https://www.mdpi.com/1424-8220/24/16/5103/pdf).
- The scales differ by design: VP8 luma AC step 4-284 over 128 indices ([RFC 6386, 14.1](https://www.rfc-editor.org/rfc/rfc6386.txt)); AV1 8-bit luma AC step 4-1828 over 256 indices, with a different table for each bit depth ([AV1 spec, dequantization functions](https://raw.githubusercontent.com/AOMediaCodec/av1-spec/master/08.decoding.process.md)). In H.264 the step doubles every 6 QP ([Tagliasacchi & Tubaro 2010, eq. 3](https://web.archive.org/web/2015id_/http://home.deib.polimi.it/tagliasa/publications/2010/WIAMIS2010_Tagliasacchi.pdf)).
- Which codec looks better also depends on the metric and content. On 24 Kodak photos JPEG XL beat WebP on all 24 by SSIMULACRA2 but on only 1 by PSNR — [Ohida 2026](https://journal.utripoli.edu.ly/index.php/Alqalam/article/download/2242/1662) (weakly edited journal, published 2026-12-22; treat as supporting only). CID22 likewise reports "notable differences between categories": AVIF leads on diagrams and logos, not on landscapes — [CID22, "Results by image category"](https://cloudinary-marketing-res.cloudinary.com/image/upload/v1682076683/CID22.pdf).
- A 2025 benchmark covers 10 codecs, 310 configurations, up to 101 quality settings and 28 metrics with downloadable data. It could be used to measure a cross-codec mapping and its error — [SPCP paper](https://fukushimalab.github.io/spcp/PCS2025_fukushima.pdf).

### Inferences
- Step sizes could be converted to a common unit using each transform's scale factor. That would compare nominal rounding only. It ignores block size, prediction, matrices, adaptive quantisation, encoder decisions about dropping small values, and clean-up filters. **Recommendation: do not convert; compare pixels instead.**
- Safe order of trust from headers: (1) true lossless beats lossy only if its own source was clean; (2) 4:4:4 versus 4:2:0 is a hard fact; (3) quantiser difference counts only for same codec, same chroma format and bit depth, and a large gap.
- A PNG or lossless WebP made from a bad JPEG has perfect headers. Header facts must never overrule pixel evidence of earlier damage.

### Gaps
- No study was found that reports how often a header quantiser alone ranks two WebP, two AVIF or two HEIC files of the same picture correctly. No accuracy figure exists to quote.
- CID22 numeric spread values were readable only from the figure, so none are quoted.

---

## 3. What pixel traces do the codecs leave, and which published deterministic detectors find them?

### Takeaway
The JPEG trick (a fixed 8x8 grid with evenly spaced coefficient values) does not carry over. Blocks vary in size, the rounding is applied to the *difference from a prediction*, and filters then smooth the edges. The best-supported deterministic idea is **re-encoding**: compress the pixels again with the suspected codec at each setting, and look for the setting where almost nothing changes.

### Cited Findings

**Traces by codec**

| | WebP / VP8 | HEIC / HEVC | AVIF / AV1 |
|---|---|---|---|
| Transform blocks | 4x4 DCT, plus a second transform on the 16 DC values of a 16x16 block | 4x4 to 32x32 | 4x4 to 64x64 |
| Prediction from neighbours | yes | 35 luma modes, 4x4 to 64x64 | yes |
| Clean-up filters | one loop filter on 16x16 and 4x4 edges | edge filter on an 8-pixel grid, plus SAO | edge filter, then CDEF (8x8 units), then loop restoration (64-256 units) |
| Chroma | always 4:2:0 | varies | varies |
| Added fake grain | no | — | yes, optional |

Sources: [RFC 6386, sections 14-15](https://www.rfc-editor.org/rfc/rfc6386.txt); [Furushita et al., Table 1 and section 2.2](https://www.mdpi.com/1424-8220/24/16/5103/pdf); [HEVC filter code, loops stepping by 8](https://github.com/libav/libav/raw/master/libavcodec/hevc_filter.c); [AV1 spec semantics, transform sizes](https://raw.githubusercontent.com/AOMediaCodec/av1-spec/master/07.bitstream.semantics.md); [AV1 technical overview, filter sections and Figure 31](https://arxiv.org/pdf/2008.06091).

- VP8 predicts from pixels **before** the loop filter is applied, and the filter must be skipped entirely at level 0 — [RFC 6386, sections 15 and 15.1](https://www.rfc-editor.org/rfc/rfc6386.txt). cwebp's default filter strength is 60, not 0 — [cwebp docs, `-f`](https://raw.githubusercontent.com/webmproject/libwebp/main/doc/tools.md). libwebp ties the filter strength to the quantiser and sets it to 0 when very weak — [quant_enc.c, `SetupFilterStrength`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/quant_enc.c).
- libaom's comment on its own CDEF filter: full CDEF "has been found to blur images at medium and high quality", so "iq" tuning turns it off for quantiser index 0-32 and reduces it for 33-220 — [av1_cx_iface.c](https://aomedia.googlesource.com/aom/+/refs/heads/main/av1/av1_cx_iface.c).
- AV1 grain synthesis: real grain can be removed before encoding and artificial grain, generated from parameters, added after decoding — [Norkin & Birkbeck 2018](https://norkin.org/pdf/DCC_2018_AV1_film_grain.pdf); [AV1 overview, film grain section](https://arxiv.org/pdf/2008.06091). dav1d applies it by default — [dav1d.h, `apply_grain`](https://code.videolan.org/videolan/dav1d/-/raw/master/include/dav1d/dav1d.h).

**Published detectors that need little or no training**

1. **Re-encoding test for HEIC ("coding ghosts").** Re-encode the image at QP 1-51, measure mean absolute difference each time, repeat on a copy shifted by 15 pixels as a control, and subtract. In the published example a single-compressed QP 24 image shows a peak at 24; an image compressed at 35 then 24 shows peaks at both — [Furushita et al. 2024, section 4.1, Figure 5](https://www.mdpi.com/1424-8220/24/16/5103/pdf).
   - Results for finding an *earlier* compression using only this signal (AUC; 0.5 is chance), 300 photos at 1200x800, libheif/x265: 0.84-1.0 when the first QP was at least 10 higher than the second; anywhere from 0.41 to 0.99 for smaller gaps; 0.2-0.62 when equal; 0.36-0.69 when the first QP was lower — [Tables 2-4, top halves](https://www.mdpi.com/1424-8220/24/16/5103/pdf).
   - **It was near or below chance at high quality.** With GIMP qualities 90/85/70 (the paper equates them to QP 2/4/12), the plain signal gave AUC 0.26-0.52 even with GIMP used for both steps ([Table 5, top half](https://www.mdpi.com/1424-8220/24/16/5103/pdf)), and 0.16-0.75 when GIMP and libheif were mixed ([Tables 6-7, top halves](https://www.mdpi.com/1424-8220/24/16/5103/pdf)). The authors also say that mixing encoder software makes detection harder (section 5.5).
   - Adding 44 features and a trained classifier raised mixed-case accuracy from about 60% to 81% — [section 5.2, Figure 9](https://www.mdpi.com/1424-8220/24/16/5103/pdf). *Trained, for comparison only; it also needs the HEIC file, not just pixels.*
2. **Re-encoding test to name the codec (video).** The method rests on lossy coding being "almost idempotent": repeating it with the same codec and settings changes little. Tested on MPEG-2, MPEG-4, H.264 and DIRAC, 2,268 sequences. After a second, nearly lossless compression, accuracy was 0.90-1.00; after strong recompression it fell to 0.43-0.86 — [Bestagini et al. 2016, "Codec Identification", Table VI](https://web.archive.org/web/2020id_/https://re.public.polimi.it/bitstream/11311/997220/1/paper.pdf). **Not tested on VP8, HEVC, AV1 or still images.**
3. **Rounding-step recovery from decoded pixels for a predictive codec.** Rebuild the prediction, transform the difference, and find the step size whose multiples fit best. On three H.264 videos the QP was wrong in 0-6.8% of frames, mean error 0-0.3. A typical error is exactly half the true step — [Tagliasacchi & Tubaro 2010, Table 3](https://web.archive.org/web/2015id_/http://home.deib.polimi.it/tagliasa/publications/2010/WIAMIS2010_Tagliasacchi.pdf). Conditions: tiny test set, 352x288 video, QP 24-40, one QP per frame, results shown for frames predicted from other frames. The authors say the principle extends to still-type frames but show no numbers for that.
4. **Chroma upsampling trace (JPEG).** Upsampled chroma shows different statistics for odd-even and even-odd neighbour pairs; a two-sample Kolmogorov-Smirnov test detects it, and it survives cropping — [Color bitmap JPEG detector, 2021](https://doi.org/10.1109/ojsp.2021.3075917) (abstract only; no accuracy figure seen).

**What defeats them, per the sources**: recompression at equal or stronger settings; a different encoder implementation; block-varying quantisers (method 3 assumes one per frame); high quality, where little trace is left.

### Inferences
- For a HEIC or WebP decoded straight to PNG there is no second compression to hide the first, so the re-encoding test may face an easier case than the published one, whose poor high-quality results are still a warning. **This is untested reasoning.** It must be validated, including on pictures that were never compressed, which will produce false dips.
- Cost: the HEIC test is 102 encodes per picture. One 2026 test measured AVIF at 439 ms per 768x512 image, single thread ([Ohida 2026, Table 8](https://journal.utripoli.edu.ly/index.php/Alqalam/article/download/2242/1662)), so a 51-step AVIF sweep with a shifted control is about 45 s of CPU per small image. Only sensible as a tie-breaker, on a crop.
- WebP is the best candidate for a from-scratch rounding-step test: fixed 4x4 transform, few prediction modes, one public step table. But at default settings the loop filter alters pixels at 4x4 edges, and prediction used the *unfiltered* pixels, which are gone. It could work cleanly only when the filter level is 0 or in untouched blocks. RGB conversion rounding adds noise. No publication was found that does this.
- For AV1 the same approach looks impractical: many transform shapes, matrices, per-block quantisers, and three filters.
- A plain 8x8 blockiness score is invalid here. It can report "clean" for a heavily smoothed AVIF.

### Gaps
- No published deterministic still-image detector for VP8/WebP or AV1/AVIF was found after searches of Crossref, OpenAlex and the web. Absence from these searches is not proof of absence.
- The earlier HEIF ghost paper ([DOI 10.1007/978-981-97-3562-4_25](https://doi.org/10.1007/978-981-97-3562-4_25)) and a 2024 paper said to estimate the first HEIF quantiser were not accessible.
- HEVC details were taken from papers and decoder code, not the ITU text.

---

## 4. Can the codec be identified from pixels without a trained model?

### Takeaway
Not with published evidence for WebP, AVIF and HEIC. The only study covering them uses a trained network. It works very well at strong compression, about 85% at high quality, and generalises badly. Re-encoding tests are a plausible training-free route but have no published results for these codecs.

### Cited Findings
Source for this block: [Hafner, Radovic, Langer, Findenig, Uhl, IH&MMSec 2024](https://doi.org/10.1145/3658664.3659648) (CC BY; full text read from an [archived copy](https://web.archive.org/web/20250130060752/https://dl.acm.org/doi/pdf/10.1145/3658664.3659648)).
- Setup: ResNet-18, 10 classes (AVIF, BPG, HEIC, JPEG, JPEG 2000, JPEG XL, three JPEG XR variants, WebP), DIV2K photos cropped to 512x512, sizes 5-100 kB (compression ratio 94 down to 4.7), default encoder settings via Pillow and pillow_heif (section 3).
- **There is no "uncompressed" class**, so it cannot answer "was this ever compressed?" (section 3.2, list of 10 codecs).
- All sizes mixed, correct per 1,000: HEIC 983, WebP 982, AVIF 950, BPG 901 (Figure 6).
- Only the highest quality (100 kB), correct per 500: HEIC 488 (98%), WebP 437 (87%), AVIF 430 (86%), BPG 396 (79%) (Figure 7; percentages calculated here).
- A network trained at one compression strength is poor at others: "generalisability is poor"; trained on 100 kB and tested on 5 kB, or the reverse, accuracy is below 20% (section 4, Figures 4 and 8).
- AVIF is often confused with everything else; the authors suggest its artefacts are "rather general purpose ones" (section 4.1).
- Using a network trained only on ordinary photos (ImageNet), without teaching it about codecs, failed: images grouped by content, not by codec (Figure 3).

Other trained work, for comparison:
- WebP then JPEG versus single or double JPEG: average accuracy 0.942 on 128x128 images. The authors report differences in 4x4 and 8x8 DCT coefficient distributions and in high-frequency spectrum — [Li et al. 2024](https://doi.org/10.1109/tcsvt.2024.3431669) (abstract only). This supports the existence of a 4x4 trace that survives a JPEG save.

### Inferences
- The app does not need the codec's name. "Which copy lost more" is an easier and more useful question than "which codec was it".
- If a hint is ever wanted, a dip in the re-encoding test for one codec and not the others is the only training-free evidence with a published basis. Report it as a hint, never as a fact.

### Gaps
- No test of any method was found on WebP/AVIF/HEIC images later resized, or saved again as medium-quality JPG with these three codecs as alternatives. No work was found on drawings, screenshots or anime-style art; the photo dataset is a serious limitation.

---

## 5. With two aligned copies, how can the lossier one be exposed?

### Takeaway
No paper was found that takes two aligned copies and decides which lost more for these codecs. The nearest published idea is asymmetry: if A can be turned into B by a known operation but not the reverse, A is the ancestor. Measurable cues (lost texture, half-resolution chroma, noise in flat areas) follow from how the codecs work, but need validation.

### Cited Findings
- **Image phylogeny.** For near-duplicates, estimate the operation (resampling, crop, colour change, lossy compression) that best turns A into B, and measure what remains. The measure is deliberately asymmetric, and is used to infer which copy came from which — [Dias, Rocha, Goldenstein 2012, "Image Phylogeny by Minimal Spanning Trees"](https://doi.org/10.1109/TIFS.2011.2169959), sections I-III. It establishes *ancestry*, not quality.
- **Chroma loss can be large and visible.** Thin red text on white, original stroke colour (208, 19, 19): 4:2:0 codecs gave about (148-154, 42-45, 42-46); 4:4:4 AVIF gave (204, 20, 27). Best SSIMULACRA2 score reached was 65.5-66.4 for the 4:2:0 encodes at any bitrate, 92.4 for 4:4:4 AVIF — [Ohida 2026, section RQ4](https://journal.utripoli.edu.ly/index.php/Alqalam/article/download/2242/1662) (one synthetic image, weakly edited journal).
- **Metrics can hide local loss.** With whole-image SSIM matched to within 0.001, WebP still scored lower than JPEG in a fixed terrain window in all 11 qualifying crops — [Kuo 2026](https://doi.org/10.1109/access.2026.3764409) (abstract only; small set). Compare region by region, not with one global number.
- **Which metric to trust, if a reference existed.** Against human scores in CID22: SSIMULACRA 2 rank correlation 0.882, DSSIM 0.840, VMAF 0.816, SSIM 0.758 — [CID22, metric plots](https://cloudinary-marketing-res.cloudinary.com/image/upload/v1682076683/CID22.pdf). SSIMULACRA 2 was introduced in the same paper, so this favours its own authors' metric.
- Grain is "difficult to compress", and some filters "may additionally suppress film grain" — [Norkin & Birkbeck 2018](https://norkin.org/pdf/DCC_2018_AV1_film_grain.pdf). This supports lost fine noise as a sign of compression.

### Inferences
All of these are untested proposals. **A difference metric between two copies is symmetric: it shows how far apart they are, never which is worse.** Direction has to come from one of these:

| Cue | How to read it | What fools it |
|---|---|---|
| Half-resolution chroma | Halve and restore each copy's chroma. A copy that barely changes has no fine chroma. If the other changes a lot *at the same edges*, it kept more | Both came from a 4:2:0 source; naturally smooth colour; grey pictures; different upsamplers |
| Fine texture | In textured areas, compare fine-detail energy; lower suggests smoothing | Sharpening, added noise, AV1 fake grain, JPEG ringing: all *raise* energy without adding real detail |
| Flat areas | Where one copy is exactly constant, any variation in the other is extra | The "flat" copy may be the over-smoothed one, or palette-reduced, with real texture removed |
| Shared detail | Fine detail that matches in position and sign in both copies is probably real; detail present in only one is either real detail lost by the other, or an artefact | Needs exact alignment; no published error rate |
| Re-encoding asymmetry | If encoding A at some setting gives nearly B, but nothing turns B into A, A is probably the ancestor | Different encoder or version; extra steps between copies |

- Suggested rule: require at least two independent cues to agree, evaluated per region, and otherwise report "no clear difference". Flat-area and fine-detail cues contradict each other exactly when one copy is over-smoothed, so neither may decide alone.
- AV1 fake grain is the worst case: the copy looks more detailed and holds less. If the AVIF file exists, check `apply_grain`; decode with grain off for measurement. After re-saving to PNG no published way to spot it was found.
- For decoding inside the app, use the same decoder and settings for every file. libwebp alone offers different chroma upsampling, filter bypass and dithering options ([decode.h](https://raw.githubusercontent.com/webmproject/libwebp/main/src/webp/decode.h)), and avifdec has five upsampling modes ([avifdec docs](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/doc/avifdec.1.md)).

### Gaps
- No published accuracy for any row of the table with WebP, AVIF or HEIC. Thresholds must be set on the app's own test pairs with known history.

---

## 6. Special cases

### Takeaway
Flat graphics and text make chroma loss easy to see and texture cues useless. Near-lossless WebP is reported as lossless by its header. Animated WebP can mix lossy and lossless frames. HDR and 10-bit files lose data in Pillow before any comparison starts.

### Cited Findings
- **Flat graphics and text.** 4:2:0 puts a ceiling on coloured thin text however high the bitrate (figures in section 5) — [Ohida 2026](https://journal.utripoli.edu.ly/index.php/Alqalam/article/download/2242/1662).
- **Sharp YUV** is a different RGB-to-YUV conversion chosen at encode time (`-sharp_yuv`, off unless requested) — [cwebp docs](https://raw.githubusercontent.com/webmproject/libwebp/main/doc/tools.md). The result is still 4:2:0, and it can in principle be used with any codec — [SPCP paper, WebP paragraph](https://fukushimalab.github.io/spcp/PCS2025_fukushima.pdf).
- **Near-lossless WebP.** Pixels whose neighbours are all close are left untouched. Others have each channel rounded to a multiple of 2, 4, 8, 16 or 32 (or 255). Border pixels are kept. Images with both sides under 64 pixels are skipped — [near_lossless_enc.c](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/near_lossless_enc.c). That path runs only when neither palette nor prediction is used ([vp8l_enc.c, line 1651](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/vp8l_enc.c)); with prediction, the *prediction error* is rounded instead ([predictor_enc.c, `NearLossless`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/predictor_enc.c)); with a palette it is disabled (same vp8l_enc.c, line 1175).
- **Transparent areas.** Lossless WebP by default discards RGB values under fully transparent pixels unless `exact` is set — [encode.h](https://raw.githubusercontent.com/webmproject/libwebp/main/src/webp/encode.h).
- **Lossy alpha.** Alpha can be level-reduced; the `ALPH` header flags it as preprocessing 1, but only as information — [RFC 9649, Alpha chunk](https://www.rfc-editor.org/rfc/rfc9649.txt).
- **Animated WebP.** Each frame carries its own VP8 or VP8L data and can be blended over the previous frame — [RFC 9649, animation](https://www.rfc-editor.org/rfc/rfc9649.txt). libwebp reports `format` 0 for undefined/mixed — [decode.h](https://raw.githubusercontent.com/webmproject/libwebp/main/src/webp/decode.h). `webpinfo -summary` counts VP8 and VP8L frames separately — [webpinfo.c](https://raw.githubusercontent.com/webmproject/libwebp/main/examples/webpinfo.c).
- **HDR / 10-bit.** Pillow decodes all AVIF to 8-bit RGB(A) — [Pillow docs](https://raw.githubusercontent.com/python-pillow/Pillow/main/docs/handbook/image-file-formats.rst). pillow-heif keeps depth with `convert_hdr_to_8bit=False` — [readme](https://raw.githubusercontent.com/bigcat88/pillow_heif/master/README.md). AV1 uses different step tables for 8, 10 and 12 bits, so the same index is a different step — [AV1 spec, dequantization functions](https://raw.githubusercontent.com/AOMediaCodec/av1-spec/master/08.decoding.process.md). AVIF may also hold a gain map — [avifutil.c](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/apps/shared/avifutil.c).

### Inferences
- Near-lossless detection, only for the no-prediction path: outside smooth areas, channel values would be almost all multiples of 2, 4, 8, 16 or 32, while smooth areas use all values. Checkable from pixels in any lossless re-save. With prediction the final values need not be multiples, so this test misses it. Posterised art can mimic it. No published detector was found.
- On flat graphics, the most useful checks are the number of distinct colours, extra colours next to edges, and whether chroma edges are as sharp as luma edges. Texture and noise cues should be switched off.
- Sharp YUV can make a 4:2:0 copy look sharper at coloured edges, weakening the half-resolution chroma cue. The header (always 4:2:0 for lossy WebP) still settles it when the file exists.
- Ignore RGB under fully transparent pixels when comparing copies.
- Compare animated files frame by frame after compositing, or exclude them. A single header number is meaningless for mixed frames.
- Never compare a 10-bit/HDR copy with an 8-bit copy through Pillow's 8-bit output and then call them equal. Flag these pairs for separate handling.

### Gaps
- No forensic study was found on sharp YUV, near-lossless WebP, animated WebP, or HDR AVIF/HEIC.

---

## Suggested order of methods for the engineer (inference)
1. **Read headers** when the file is WebP/AVIF/HEIC: lossy or lossless, chroma format, bit depth, grain flag. Cheap and exact.
2. **Use the quantiser only** for same codec, chroma format and bit depth, with a large gap, and still as one vote.
3. **Compare the aligned pixels region by region**: chroma resolution, shared fine detail, flat areas. Need two agreeing cues.
4. **Re-encoding test** on a crop, as an optional tie-breaker for suspected HEIC or WebP, after validation.
5. **Do not** attempt to name the codec from pixels, convert quantisers between codecs, or use an 8x8 blockiness score on these formats.
6. Before trusting anything in steps 3-4, build test pairs with known history (including never-compressed pictures and flat art) and measure the error rate, because the literature gives none.
