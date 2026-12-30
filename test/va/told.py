"""What a chip should be told about each picture of a film, going by what FFmpeg reads in its headers, and what the made-up driver was told."""
import re, struct, subprocess
import coded

# How libva's headers lay out what's said of a picture: where each number is, and its size (B, b, H, h, I, i), or names and widths of bits.
AV1 = {
    "profile": (0, "B"), "order_hint_bits_minus_1": (1, "B"), "bit_depth_idx": (2, "B"), "matrix_coefficients": (3, "B"), "frame_width_minus1": (32, "H"), "frame_height_minus1": (34, "H"),
    "ref_frame_idx": (72, "7B"), "primary_ref_frame": (79, "B"), "order_hint": (80, "B"), "feature_data": (88, "64h"), "feature_mask": (216, "8B"),
    "grain_seed": (244, "H"), "num_y_points": (246, "B"), "point_y_value": (247, "14B"), "point_y_scaling": (261, "14B"), "num_cb_points": (275, "B"), "point_cb_value": (276, "10B"), "point_cb_scaling": (286, "10B"),
    "num_cr_points": (296, "B"), "point_cr_value": (297, "10B"), "point_cr_scaling": (307, "10B"), "ar_coeffs_y": (317, "24b"), "ar_coeffs_cb": (341, "25b"), "ar_coeffs_cr": (366, "25b"),
    "cb_mult": (391, "B"), "cb_luma_mult": (392, "B"), "cb_offset": (394, "H"), "cr_mult": (396, "B"), "cr_luma_mult": (397, "B"), "cr_offset": (398, "H"), "tile_cols": (416, "B"), "tile_rows": (417, "B"),
    "width_in_sbs_minus_1": (418, "63H"), "height_in_sbs_minus_1": (544, "63H"), "context_update_tile_id": (672, "H"), "superres_scale_denominator": (680, "B"), "interp_filter": (681, "B"),
    "filter_levels": (682, "4B"), "ref_deltas": (687, "8b"), "mode_deltas": (695, "2b"), "base_qindex": (697, "B"), "y_dc_delta_q": (698, "b"), "u_dc_delta_q": (699, "b"), "u_ac_delta_q": (700, "b"),
    "v_dc_delta_q": (701, "b"), "v_ac_delta_q": (702, "b"), "cdef_damping_minus_3": (712, "B"), "cdef_bits": (713, "B"), "cdef_y_strengths": (714, "8B"), "cdef_uv_strengths": (722, "8B"),
}
AV1_BITS = {
    4: "still_picture use_128x128_superblock enable_filter_intra enable_intra_edge_filter enable_interintra_compound enable_masked_compound enable_dual_filter enable_order_hint enable_jnt_comp enable_cdef mono_chrome color_range subsampling_x subsampling_y chroma_sample_position film_grain_params_present",
    84: "segmentation_enabled segmentation_update_map segmentation_temporal_update segmentation_update_data", 240: "apply_grain chroma_scaling_from_luma grain_scaling_minus_8:2 ar_coeff_lag:2 ar_coeff_shift_minus_6:2 grain_scale_shift:2 overlap_flag clip_to_restricted_range",
    676: "frame_type:2 show_frame showable_frame error_resilient_mode disable_cdf_update allow_screen_content_tools force_integer_mv allow_intrabc use_superres allow_high_precision_mv is_motion_mode_switchable use_ref_frame_mvs disable_frame_end_update_cdf uniform_tile_spacing_flag allow_warped_motion large_scale_tile",
    686: "sharpness_level:3 mode_ref_delta_enabled mode_ref_delta_update", 704: "using_qmatrix qm_y:4 qm_u:4 qm_v:4",
    708: "delta_q_present delta_q_res:2 delta_lf_present delta_lf_res:2 delta_lf_multi tx_mode:2 reference_select reduced_tx_set skip_mode_present", 730: "lr_y:2 lr_cb:2 lr_cr:2 lr_unit_shift:2 lr_uv_shift",
}
for i in range(7): AV1[f"wmtype{i}"] = (732 + 56 * i, "I"); AV1[f"wmmat{i}"] = (736 + 56 * i, "6i"); AV1[f"wminvalid{i}"] = (768 + 56 * i, "B")
VP9 = {"frame_width": (0, "H"), "frame_height": (2, "H"), "filter_level": (40, "B"), "sharpness_level": (41, "B"), "log2_tile_rows": (42, "B"), "log2_tile_columns": (43, "B"), "frame_header_length_in_bytes": (44, "B"),
       "first_partition_size": (46, "H"), "tree_probs": (48, "7B"), "pred_probs": (55, "3B"), "profile": (58, "B"), "bit_depth": (59, "B")}
VP9_BITS = {36: "subsampling_x subsampling_y frame_type show_frame error_resilient_mode intra_only allow_high_precision_mv mcomp_filter_type:3 frame_parallel_decoding_mode reset_frame_context:2 refresh_frame_context frame_context_idx:2 segmentation_enabled segmentation_temporal_update segmentation_update_map last:3 last_bias golden:3 golden_bias alt:3 alt_bias lossless"}

# The same for what's told of H.264 and HEVC to encode: of all pictures, of one, and of its only piece.
H264 = [({"level_idc": (1, "B"), "intra_period": (4, "I"), "intra_idr_period": (8, "I"), "ip_period": (12, "I"), "bits_per_second": (16, "I"), "max_num_ref_frames": (20, "I"), "picture_width_in_mbs": (24, "H"), "picture_height_in_mbs": (26, "H"),
          "bit_depth_luma_minus8": (32, "B"), "bit_depth_chroma_minus8": (33, "B"), "frame_cropping_flag": (1068, "B"), "frame_crop_left_offset": (1072, "I"), "frame_crop_right_offset": (1076, "I"), "frame_crop_top_offset": (1080, "I"), "frame_crop_bottom_offset": (1084, "I"),
          "vui_parameters_present_flag": (1088, "B"), "aspect_ratio_idc": (1096, "B"), "sar_width": (1100, "I"), "sar_height": (1104, "I"), "num_units_in_tick": (1108, "I"), "time_scale": (1112, "I")},
         {28: "chroma_format_idc:2 frame_mbs_only_flag mb_adaptive_frame_field_flag seq_scaling_matrix_present_flag direct_8x8_inference_flag log2_max_frame_num_minus4:4 pic_order_cnt_type:2 log2_max_pic_order_cnt_lsb_minus4:4 delta_pic_order_always_zero_flag",
          1092: "aspect_ratio_info_present_flag timing_info_present_flag bitstream_restriction_flag log2_max_mv_length_horizontal:5 log2_max_mv_length_vertical:5 fixed_frame_rate_flag low_delay_hrd_flag motion_vectors_over_pic_boundaries_flag"}),
        ({"pic_parameter_set_id": (616, "B"), "seq_parameter_set_id": (617, "B"), "last_picture": (618, "B"), "frame_num": (620, "H"), "pic_init_qp": (622, "B"), "num_ref_idx_l0_active_minus1": (623, "B"), "num_ref_idx_l1_active_minus1": (624, "B"), "chroma_qp_index_offset": (625, "b"), "second_chroma_qp_index_offset": (626, "b")},
         {628: "idr_pic_flag reference_pic_flag:2 entropy_coding_mode_flag weighted_pred_flag weighted_bipred_idc:2 constrained_intra_pred_flag transform_8x8_mode_flag deblocking_filter_control_present_flag redundant_pic_cnt_present_flag pic_order_present_flag pic_scaling_matrix_present_flag"}),
        ({"macroblock_address": (0, "I"), "num_macroblocks": (4, "I"), "macroblock_info": (8, "I"), "slice_type": (12, "B"), "pic_parameter_set_id": (13, "B"), "idr_pic_id": (14, "H"), "pic_order_cnt_lsb": (16, "H"), "direct_spatial_mv_pred_flag": (32, "B"), "num_ref_idx_active_override_flag": (33, "B"),
          "cabac_init_idc": (3118, "B"), "slice_qp_delta": (3119, "b"), "disable_deblocking_filter_idc": (3120, "B")}, {})]
HEVC = [({"general_profile_idc": (0, "B"), "general_level_idc": (1, "B"), "general_tier_flag": (2, "B"), "intra_period": (4, "I"), "intra_idr_period": (8, "I"), "ip_period": (12, "I"), "bits_per_second": (16, "I"), "pic_width_in_luma_samples": (20, "H"), "pic_height_in_luma_samples": (22, "H"),
          "log2_min_luma_coding_block_size_minus3": (28, "B"), "log2_diff_max_min_luma_coding_block_size": (29, "B"), "log2_min_transform_block_size_minus2": (30, "B"), "log2_diff_max_min_transform_block_size": (31, "B"), "max_transform_hierarchy_depth_inter": (32, "B"), "max_transform_hierarchy_depth_intra": (33, "B"), "vui_parameters_present_flag": (52, "B")},
         {24: "chroma_format_idc:2 separate_colour_plane_flag bit_depth_luma_minus8:3 bit_depth_chroma_minus8:3 scaling_list_enabled_flag strong_intra_smoothing_enabled_flag amp_enabled_flag sample_adaptive_offset_enabled_flag pcm_enabled_flag pcm_loop_filter_disabled_flag sps_temporal_mvp_enabled_flag"}),
        ({"collocated_ref_pic_index": (452, "B"), "last_picture": (453, "B"), "pic_init_qp": (454, "B"), "diff_cu_qp_delta_depth": (455, "B"), "pps_cb_qp_offset": (456, "b"), "pps_cr_qp_offset": (457, "b"), "nal_unit_type": (505, "B")},
         {508: "idr_pic_flag coding_type:3 reference_pic_flag dependent_slice_segments_enabled_flag sign_data_hiding_enabled_flag constrained_intra_pred_flag transform_skip_enabled_flag cu_qp_delta_enabled_flag weighted_pred_flag weighted_bipred_flag transquant_bypass_enabled_flag tiles_enabled_flag entropy_coding_sync_enabled_flag loop_filter_across_tiles_enabled_flag pps_loop_filter_across_slices_enabled_flag scaling_list_data_present_flag"}),
        ({"slice_segment_address": (0, "I"), "num_ctu_in_slice": (4, "I"), "slice_type": (8, "B"), "slice_pic_parameter_set_id": (9, "B"), "num_ref_idx_l0_active_minus1": (10, "B"), "num_ref_idx_l1_active_minus1": (11, "B"), "max_num_merge_cand": (1034, "B"), "slice_qp_delta": (1035, "b")},
         {1040: "last_slice_of_pic_flag dependent_slice_segment_flag colour_plane_id:2 slice_temporal_mvp_enabled_flag slice_sao_luma_flag slice_sao_chroma_flag num_ref_idx_active_override_flag mvd_l1_zero_flag cabac_init_flag slice_deblocking_filter_disabled_flag:2 slice_loop_filter_across_slices_enabled_flag collocated_from_l0_flag"})]

def read(d, fields, bits):
    d = d + bytes(8); out = {}
    for name, (at, how) in fields.items(): v = struct.unpack_from("<" + how, d, at); out[name] = v[0] if how[0].isalpha() else list(v)
    for at, names in bits.items():
        v = int.from_bytes(d[at:at + 4], "little")
        for n in names.split(): n, _, w = n.partition(":"); w = int(w or 1); out[n] = v & (1 << w) - 1; v >>= w
    return out

def said(path):
    """What FFmpeg reads: for each packet, its parts, each with a kind, its numbers, and where the last of them ends."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-c", "copy", "-bsf:v", "trace_headers", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    packets = []; now = None
    for l in r.stderr.splitlines():
        if not l.startswith("[trace_headers"): continue
        l = l.split("] ", 1)[1].strip()
        if l.startswith("Packet:"): packets.append([]); continue
        if not packets: continue
        if l == "OBU header" or l == "Frame": now = {"kind": l, "end": 0}; packets[-1].append(now); continue
        # What comes behind the pictures of a packet belongs to none of them.
        if l.startswith("Superframe"): now = None; continue
        m = re.match(r"(\d+)\s+(\S+)\s+([01]+) = (-?\d+)$", l)
        if m and now is not None: now[m[2]] = int(m[4]); now["end"] = int(m[1]) + len(m[3])
    return packets

def every(e, name, n, other=0): return [e.get(f"{name}[{i}]", other) for i in range(n)]

class Seen:
    """What's in the eight places: which picture, as the driver counts them, which is shown for it, and what it said."""
    def __init__(s): s.slots = [None] * 8; s.n = 0; s.shown = []; s.all = []
    def take(s, told, refs, renews, shown, kept):
        s.n += 1; told["refs"] = refs; s.all.append(told); mine = dict(kept, n=s.n, seen=s.n + (100000 if kept.get("noise") else 0), w=kept["w"], h=kept["h"])
        for i in range(8):
            if renews >> i & 1: s.slots[i] = mine
        if shown: s.shown.append(mine)

def av1(path):
    """What the chip should be told, and which pictures are shown."""
    s = Seen(); q = {}; first = {"ref": [1, 0, 0, 0, -1, 0, -1, -1], "mode": [0, 0], "data": [0] * 64, "mask": [0] * 8}
    for packet in said(path):
        for e in packet:
            if e.get("obu_type") == 1: q = e
            if e.get("obu_type") not in (3, 6): continue
            if e.get("show_existing_frame"):
                p = s.slots[e["frame_to_show_map_idx"]]; s.shown.append(p)
                if p["key"]: s.slots = [p] * 8
                continue
            g = e.get; kind = g("frame_type", 0); key = kind == 0; intra = kind in (0, 2); show = g("show_frame", 1); sturdy = g("error_resilient_mode", int(kind == 3 or key and show)); after = g("primary_ref_frame", 7); refs = every(e, "ref_frame_idx", 7)
            assert not g("frame_refs_short_signaling"), "short"
            old = s.slots[refs[after]] if after < 7 else first
            w, h = g("frame_width_minus_1", q["max_frame_width_minus_1"]) + 1, g("frame_height_minus_1", q["max_frame_height_minus_1"]) + 1
            for i in range(7):
                if g(f"found_ref[{i}]"): w, h = s.slots[refs[i]]["w"], s.slots[refs[i]]["h"]
            wider = g("coded_denom", -1) + 9; across = (w * 8 + wider // 2) // wider; side = 128 if q["use_128x128_superblock"] else 64
            deep = 10 if q["high_bitdepth"] else 8; gray = q.get("mono_chrome", 0)
            t = {n: q.get(n, 0) for n in "still_picture use_128x128_superblock enable_filter_intra enable_intra_edge_filter enable_interintra_compound enable_masked_compound enable_dual_filter enable_order_hint enable_jnt_comp enable_cdef color_range film_grain_params_present order_hint_bits_minus_1".split()}
            t.update({n: g(n, 0) for n in "order_hint disable_cdf_update allow_screen_content_tools allow_intrabc use_superres allow_high_precision_mv is_motion_mode_switchable use_ref_frame_mvs uniform_tile_spacing_flag allow_warped_motion segmentation_enabled context_update_tile_id delta_q_present delta_q_res delta_lf_present delta_lf_res delta_lf_multi reference_select reduced_tx_set skip_mode_present cdef_damping_minus_3 cdef_bits using_qmatrix qm_y qm_u lr_unit_shift lr_uv_shift".split()})
            t.update(profile=q["seq_profile"], bit_depth_idx=(deep - 8) // 2, matrix_coefficients=q.get("matrix_coefficients", 2), mono_chrome=gray, subsampling_x=1, subsampling_y=1, chroma_sample_position=q.get("chroma_sample_position", 0) & 1,
                     frame_width_minus1=w - 1, frame_height_minus1=h - 1, frame_type=kind, show_frame=show, showable_frame=g("showable_frame", int(show and not key)), error_resilient_mode=sturdy, primary_ref_frame=after,
                     force_integer_mv=1 if intra else g("force_integer_mv", 0), disable_frame_end_update_cdf=g("disable_frame_end_update_cdf", 1), superres_scale_denominator=wider, large_scale_tile=0,
                     interp_filter=4 if g("is_filter_switchable") else g("interpolation_filter", 0), qm_v=g("qm_v", g("qm_u", 0)), base_qindex=g("base_q_idx", 0), wmtypes=[0 if not g(f"is_global[{i}]") else 2 if g(f"is_rot_zoom[{i}]") else 1 if g(f"is_translation[{i}]") else 3 for i in range(1, 8)])
            if not intra: t["ref_frame_idx"] = refs
            def delta(n): return g(f"{n}.delta_q", 0)
            t.update(y_dc_delta_q=delta("delta_q_y_dc"), u_dc_delta_q=delta("delta_q_u_dc"), u_ac_delta_q=delta("delta_q_u_ac"))
            if not g("diff_uv_delta"): t.update(v_dc_delta_q=t["u_dc_delta_q"], v_ac_delta_q=t["u_ac_delta_q"])
            exact = not t["base_qindex"] and not t["y_dc_delta_q"] and not t["u_dc_delta_q"] and not t["segmentation_enabled"]
            t["tx_mode"] = 0 if exact else g("tx_mode", 1)
            # Places and what's different in them.
            on = g("segmentation_enabled"); new = g("segmentation_update_data", int(after == 7)) if on else 0
            t.update(segmentation_update_map=g("segmentation_update_map", int(after == 7)) if on else 0, segmentation_temporal_update=g("segmentation_temporal_update", 0), segmentation_update_data=new)
            kept = {n: old[n] for n in first}
            if not on: kept["data"], kept["mask"] = first["data"], first["mask"]
            elif new: kept["data"] = [g(f"feature_value[{i}][{j}]", 0) for i in range(8) for j in range(8)]; kept["mask"] = [sum(g(f"feature_enabled[{i}][{j}]", 0) << j for j in range(8)) for i in range(8)]
            t.update(feature_data=kept["data"], feature_mask=kept["mask"])
            if exact or t["allow_intrabc"]: kept["ref"], kept["mode"] = first["ref"], first["mode"]
            kept["ref"] = [g(f"loop_filter_ref_deltas[{i}]", v) for i, v in enumerate(kept["ref"])]; kept["mode"] = [g(f"loop_filter_mode_deltas[{i}]", v) for i, v in enumerate(kept["mode"])]
            t.update(ref_deltas=kept["ref"], mode_deltas=kept["mode"], filter_levels=every(e, "loop_filter_level", 4), sharpness_level=g("loop_filter_sharpness", 0), mode_ref_delta_enabled=g("loop_filter_delta_enabled", 0), mode_ref_delta_update=g("loop_filter_delta_update", 0))
            t.update(cdef_y_strengths=[g(f"cdef_y_pri_strength[{i}]", 0) << 2 | g(f"cdef_y_sec_strength[{i}]", 0) for i in range(8)], cdef_uv_strengths=[g(f"cdef_uv_pri_strength[{i}]", 0) << 2 | g(f"cdef_uv_sec_strength[{i}]", 0) for i in range(8)])
            for i, n in enumerate(("lr_y", "lr_cb", "lr_cr")): t[n] = [0, 3, 1, 2][g(f"lr_type[{i}]", 0)]
            if t["lr_unit_shift"]: t["lr_unit_shift"] = g("lr_unit_shift") + (1 if side == 128 else 0)
            elif side == 128 and any(t[n] for n in ("lr_y", "lr_cb", "lr_cr")): t["lr_unit_shift"] = 1
            # Tiles, which are all the same size in these films, but for the last ones.
            def tiles(size, n): step = (size + (1 << n) - 1) >> n; return [min(step, size - i) - 1 for i in range(0, size, step)]
            assert t["uniform_tile_spacing_flag"]; a = tiles(-(-across // side), g("tile_cols_log2", 0)); b = tiles(-(-h // side), g("tile_rows_log2", 0))
            t.update(tile_cols=len(a), tile_rows=len(b), width_in_sbs_minus_1=a + [0] * (63 - len(a)), height_in_sbs_minus_1=b + [0] * (63 - len(b)))
            # Noise.
            noise = g("apply_grain", 0); n = {}
            if noise:
                if g("update_grain", 1):
                    n = {k: g(k, 0) for k in "chroma_scaling_from_luma grain_scaling_minus_8 ar_coeff_lag ar_coeff_shift_minus_6 grain_scale_shift overlap_flag clip_to_restricted_range num_y_points num_cb_points num_cr_points cb_mult cb_luma_mult cb_offset cr_mult cr_luma_mult cr_offset".split()}
                    for k, m in (("y", 14), ("cb", 10), ("cr", 10)): n[f"point_{k}_value"] = every(e, f"point_{k}_value", m); n[f"point_{k}_scaling"] = every(e, f"point_{k}_scaling", m); n[f"ar_coeffs_{k}"] = [v - 128 for v in every(e, f"ar_coeffs_{k}_plus_128", 24 if k == "y" else 25, 128)]
                else: n = dict(s.slots[g("film_grain_params_ref_idx")]["grain"])
                t.update(n, grain_seed=g("grain_seed"))
            t["apply_grain"] = noise
            t["data"] = (e["end"], e["obu_size"], g("tile_size_bytes_minus1", 0) + 1 if len(a) * len(b) > 1 else 0)
            now = [0 if key and show or p is None else p["n"] for p in s.slots]
            s.take(t, now, 255 if key and show or kind == 3 else g("refresh_frame_flags", 0), show, dict(kept, noise=noise, grain=n, key=key, w=w, h=h, deep=deep))
    return s

def vp9(path):
    s = Seen(); none = {"ref": [1, 0, -1, -1], "mode": [0, 0], "data": {}, "whole": 0}; kept = dict(none); deep = 8
    for packet in said(path):
        shown = len(s.shown)
        for e in packet:
            g = e.get
            if g("show_existing_frame"): del s.shown[shown:]; s.shown.append(s.slots[g("frame_to_show_map_idx")]); continue
            key = not g("frame_type"); alone = key or g("intra_only", 0); refs = every(e, "ref_frame_idx", 3); sturdy = g("error_resilient_mode", 0); profile = g("profile_low_bit", 0) + 2 * g("profile_high_bit", 0)
            if key: deep = 8 if profile < 2 else 12 if g("ten_or_twelve_bit") else 10
            w, h = g("frame_width_minus_1", 0) + 1, g("frame_height_minus_1", 0) + 1
            for i in range(3):
                if g(f"found_ref[{i}]"): w, h = s.slots[refs[i]]["w"], s.slots[refs[i]]["h"]
            if alone or sturdy: kept = dict(none)
            kept["ref"] = [g(f"loop_filter_ref_deltas[{i}]", v) for i, v in enumerate(kept["ref"])]; kept["mode"] = [g(f"loop_filter_mode_deltas[{i}]", v) for i, v in enumerate(kept["mode"])]
            t = {n: g(n, 0) for n in "frame_type show_frame intra_only allow_high_precision_mv reset_frame_context refresh_frame_context segmentation_enabled segmentation_temporal_update segmentation_update_map".split()}
            t.update(frame_width=w, frame_height=h, subsampling_x=1, subsampling_y=1, error_resilient_mode=sturdy, frame_parallel_decoding_mode=g("frame_parallel_decoding_mode", 1), frame_context_idx=0 if alone or sturdy else g("frame_context_idx", 0),
                     mcomp_filter_type=0 if alone else 4 if g("is_filter_switchable") else [1, 0, 2, 3][g("raw_interpolation_filter_type", 0)], filter_level=g("loop_filter_level", 0), sharpness_level=g("loop_filter_sharpness", 0),
                     log2_tile_rows=g("tile_rows_log2", 0) + g("increment_tile_rows_log2", 0), log2_tile_columns=g("tile_cols_log2", 0), first_partition_size=g("header_size_in_bytes"), frame_header_length_in_bytes=(e["end"] + 7) // 8, profile=profile, bit_depth=deep)
            base = g("base_q_idx", 0); more = [g(f"delta_q_{n}.delta_q", 0) for n in ("y_dc", "uv_dc", "uv_ac")]; t["lossless"] = int(not base and not any(more))
            if not alone: t.update(last=refs[0], golden=refs[1], alt=refs[2], last_bias=g("ref_frame_sign_bias[1]"), golden_bias=g("ref_frame_sign_bias[2]"), alt_bias=g("ref_frame_sign_bias[3]"))
            on = g("segmentation_enabled")
            if on and g("segmentation_update_map"): t["tree_probs"] = [g(f"segmentation_tree_probs[{i}].prob", 255) for i in range(7)]; t["pred_probs"] = [g(f"segmentation_pred_prob[{i}].prob", 255) for i in range(3)]
            if g("segmentation_update_data"): kept["whole"] = g("segmentation_abs_or_delta_update", 0); kept["data"] = {(i, j): g(f"feature_value[{i}][{j}]", 0) * (-1 if g(f"feature_sign[{i}][{j}]") else 1) for i in range(8) for j in range(4) if g(f"feature_enabled[{i}][{j}]")}
            places = []
            for i in range(8):
                f = {j: kept["data"].get((i, j)) if on else None for j in range(4)}; clip = lambda v, m: max(0, min(m, v)); a = g("loop_filter_level", 0)
                if f[1] is not None: a = clip(f[1] if kept["whole"] else a + f[1], 63)
                # How much more, or less, is doubled where the picture as a whole has a level from 32 on, as in libvpx.
                up = g("loop_filter_level", 0) >> 5; levels = [clip(a + (((kept["ref"][r] << up) + (kept["mode"][m] << up if r else 0)) if g("loop_filter_delta_enabled") else 0), 63) for r in range(4) for m in range(2)]
                q = base if f[0] is None else clip(f[0] if kept["whole"] else base + f[0], 255)
                places.append((int(f[2] is not None) | (f[2] or 0) << 1 | int(f[3] is not None) << 3, levels, [clip(q, 255), clip(q + more[0], 255), clip(q + more[2], 255), clip(q + more[1], 255)]))
            t["places"] = places; t["data"] = None
            if g("show_frame"): del s.shown[shown:]
            s.take(t, [0 if key or p is None else p["n"] for p in s.slots], 255 if key else g("refresh_frame_flags", 0), g("show_frame"), {"w": w, "h": h, "deep": deep})
    return s

def compare(log, want):
    """What's different between what the driver was told and what it should have been, or nothing."""
    told = [l.split() for l in log.splitlines() if l.startswith("told ")]
    if len(told) != len(want.all): return f"{len(told)} pictures, not {len(want.all)}"
    steps = {}
    for l, t in zip(told, want.all):
        n = l[1]; refs = [int(x.strip(",")) for x in l[3:11]]; refs = [r % 100000 for r in refs]; size = int(l[11]); d = bytes.fromhex(l[14])
        if refs != t["refs"]: return f"picture {n} is from {refs}, not {t['refs']}"
        a = len(d) == 1160; got = read(d, AV1, AV1_BITS) if a else read(d, VP9, VP9_BITS)
        if a:
            got["wmtypes"] = [got[f"wmtype{i}"] for i in range(7)]
            for i in range(7):
                if got[f"wmtype{i}"] == 0 and (got[f"wmmat{i}"] != [0, 0, 65536, 0, 0, 65536] or got[f"wminvalid{i}"]): return f"picture {n} moves, but shouldn't"
                m = got[f"wmmat{i}"]
                if got[f"wmtype{i}"] == 2 and (m[2:4] == [65536, 0] or m[4] != -m[3] or m[5] != m[2]): return f"picture {n} doesn't turn as it should: {m}"
            end, whole, before = t["data"]
            # A flag and the size of the first tile come before the data, if there are more.
            begin = (end + 7) // 8 + (1 + before if before else 0)
            if not -24 <= whole + 8 - begin - size <= 8 and before == 0: return f"picture {n} has {size} bytes, not about {whole - begin}"
        else:
            p = bytes.fromhex(l[15]); got["places"] = []
            for i in range(8):
                q = 12 + i * 36; numbers = struct.unpack_from("<4h", p, q + 10); level = list(p[q + 2:q + 10]); flags = p[q]
                for k, v in enumerate(numbers):
                    # Which step belongs to which number: the same each time, and more for more.
                    key = (t["bit_depth"], k & 1, t["places"][i][2][k])
                    if steps.setdefault(key, v) != v: return f"picture {n} has two steps for {key}"
                got["places"].append((flags, level, t["places"][i][2]))
            t["places"] = [tuple(x) for x in t["places"]]
        for k, v in t.items():
            if k not in ("refs", "data") and got[k] != v: return f"picture {n}: {k} is {got[k]}, not {v}"
    for (deep, first, q), v in steps.items():
        if any(b[:2] == (deep, first) and b[2] < q and x > v for b, x in steps.items()): return "the steps go down"
    # The first and the last steps, from the standard.
    for key, v in {(8, 0, 0): 4, (8, 1, 0): 4, (8, 0, 255): 1828, (8, 1, 255): 1336, (10, 0, 0): 4, (10, 1, 0): 4}.items():
        if steps.get(key, v) != v: return f"the step for {key} is {steps[key]}, not {v}"
    return ""

def pattern(p):
    """What the made-up driver paints, as Y4M has it."""
    n, w, h = p["seen"], p["w"], p["h"]; n = n - 100000 + 128 if n > 100000 else n; line = bytes(range(256)) * (w // 256 + 3); out = []
    for y in range(h): s = (n * 37 + y * 3) & 255; out.append(line[s:s + w])
    for a, b in ((11, 5), (13, 7)):
        for y in range((h + 1) // 2): s = (n * a + y * b) & 255; out.append(line[s:s + (w + 1) // 2])
    return b"".join(out)

def frames(path):
    """The pictures in a Y4M file, whose size can change."""
    d = open(path, "rb").read(); at = 0
    while at < len(d):
        if d[at:at + 9] == b"YUV4MPEG2": end = d.index(b"\n", at); head = d[at:end].split(); w, h = int(head[1][1:]), int(head[2][1:]); at = end + 1
        at += 6; size = w * h + (w + 1) // 2 * ((h + 1) // 2) * 2; yield w, h, d[at:at + size]; at += size

def compare26(log, film, codec, bitrate, changed):
    """What's different between what the driver was told of H.264 or HEVC and what's in the headers, or nothing. The driver only changed those for all pictures if `changed`."""
    told = [l.split() for l in log.splitlines() if l.startswith("said ")]; heads = [e for p in coded.traced(film, codec) for e in p]; ones = [e for e in heads if "slice_type" in e]; hevc = codec == "hevc"
    if len(told) != len(ones): return f"{len(told)} pictures, not {len(ones)}"
    def last(kind): return [e for e in heads if e["kind"] == kind][-1]
    s, p = last("Sequence Parameter Set"), last("Picture Parameter Set"); tables = HEVC if hevc else H264; rate = s.get("vui_time_scale", s.get("time_scale", 0) // 2); order = 0
    if (s.get("video_full_range_flag"), s.get("colour_primaries"), s.get("transfer_characteristics")) not in ((0, 1, 1), (0, 6, 1)): return f"other colours: {s}"
    for i, (l, one) in enumerate(zip(told, ones)):
        key = l[3] != "-"; d = [bytes.fromhex(x) if x != "-" else b"" for x in l[3:6]]; g = {**p, **one}
        got = [read(x, *t) if x else {} for x, t in zip(d, tables)]; order = 0 if key else order + 1
        common = {"intra_period": rate * 2, "intra_idr_period": rate * 2, "ip_period": 1, "bits_per_second": bitrate}
        if hevc:
            block = 1 << s["log2_min_luma_coding_block_size_minus3"] + 3 + s["log2_diff_max_min_luma_coding_block_size"]; w, h = struct.unpack_from("<HH", bytes.fromhex(told[0][3]), 20)
            all = {"log2_min_transform_block_size_minus2": s["log2_min_luma_transform_block_size_minus2"], "log2_diff_max_min_transform_block_size": s["log2_diff_max_min_luma_transform_block_size"], "vui_parameters_present_flag": 0}
            mine = {"collocated_ref_pic_index": 0 if s["sps_temporal_mvp_enabled_flag"] else 255, "pic_init_qp": 26 + p["init_qp_minus26"], "idr_pic_flag": int(key), "coding_type": 1 if key else 2, "reference_pic_flag": 1, "scaling_list_data_present_flag": 0, "loop_filter_across_tiles_enabled_flag": 0, "last_picture": 0}
            piece = {"slice_segment_address": 0, "num_ctu_in_slice": -(-w // block) * -(-h // block), "num_ref_idx_l0_active_minus1": 0, "num_ref_idx_l1_active_minus1": 0, "max_num_merge_cand": 5 - g.get("five_minus_max_num_merge_cand", 0), "slice_qp_delta": 0, "last_slice_of_pic_flag": 1, "collocated_from_l0_flag": int(not key)}
            piece.update({f"slice_sao_{n}_flag": s["sample_adaptive_offset_enabled_flag"] for n in ("luma", "chroma")})
            if one.get("slice_pic_order_cnt_lsb", 0) != order: return f"picture {i} has order {one.get('slice_pic_order_cnt_lsb')}, not {order}"
            skip = {"pic_width_in_luma_samples", "pic_height_in_luma_samples", "max_transform_hierarchy_depth_inter", "max_transform_hierarchy_depth_intra"} if changed else set()
        else:
            all = {"picture_width_in_mbs": s["pic_width_in_mbs_minus1"] + 1, "picture_height_in_mbs": s["pic_height_in_map_units_minus1"] + 1, "seq_scaling_matrix_present_flag": 0, "chroma_format_idc": s.get("chroma_format_idc", 1)}
            mine = {"pic_init_qp": 26 + p["pic_init_qp_minus26"], "idr_pic_flag": int(key), "reference_pic_flag": 1, "num_ref_idx_l0_active_minus1": p["num_ref_idx_l0_default_active_minus1"], "num_ref_idx_l1_active_minus1": p["num_ref_idx_l1_default_active_minus1"], "pic_order_present_flag": p["bottom_field_pic_order_in_frame_present_flag"], "last_picture": 0}
            piece = {"macroblock_address": 0, "num_macroblocks": all["picture_width_in_mbs"] * all["picture_height_in_mbs"], "macroblock_info": 0xffffffff, "slice_type": one["slice_type"] % 5, "slice_qp_delta": 0, "direct_spatial_mv_pred_flag": 1}
            if one["frame_num"] != order % 256 or bool(one["nal_unit_type"] == 5) != key: return f"picture {i} has number {one['frame_num']}, not {order % 256}"
            skip = set()
        for what, want, have in ((common, {**all, **common}, got[0]), (0, mine, got[1]), (0, piece, got[2])):
            for k, v in have.items():
                x = want.get(k, s.get(k, 0) if what else g.get(k, 0))
                if k not in skip and v != x: return f"picture {i}: {k} is {v}, not {x}"
    return ""
