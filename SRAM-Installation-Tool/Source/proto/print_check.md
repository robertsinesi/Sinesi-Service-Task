# Printability check of the prototype kit

Made by proto/print_check.py from the STL files as oriented for printing.

| file | size (mm) | thinnest wall (0.5th pct) | thinnest plate (0.5th pct) | needs support (mm2) | short bridges (mm2) | notes |
|---|---|---|---|---|---|---|
| A/stl/01_Frame_fixed_grip_with_thumb_loop.stl | 187.5 x 111.1 x 31.4 | 2.703 | 2.999 | 911.1 | 1247.9 | overhang needing support 911.1 mm2 |
| A/stl/02_Lever_moving_grip.stl | 168 x 52 x 25.4 | 2.112 | 7.513 | 933.5 | 351.6 | overhang needing support 933.5 mm2 |
| A/stl/03_Return_spring_cap.stl | 9.6 x 9.6 x 12.8 | 0.134 | 0.821 | 0.0 | 32.0 | walls under 0.45 mm (0.5th percentile 0.134 mm) |
| A/stl/04_Carriage_block.stl | 31 x 28.7 x 54.59 | 2.262 | 1.598 | 0.0 | 462.0 | ok |
| A/stl/05_Latch_slide.stl | 47.2 x 12.55 x 13.45 | 1.249 | 1.264 | 0.0 | 21.3 | ok |
| A/stl/06_Latch_guide.stl | 50.9 x 14.21 x 5.65 | 1.199 | 0.999 | 0.0 | 51.8 | ok |
| A/stl/07_Push_pads_3_pads_web_one_piece.stl | 70.8 x 22.8 x 1.95 | 0.499 | 0.499 | 0.0 | 0.0 | thin walls, 0.499-0.8 mm (one extrusion line: prints, but weak) |
| A/stl/08_Anvil_pad_large_behind_the_connector.stl | 43.3 x 21 x 4.4 | 20.999 | 4.399 | 0.0 | 0.0 | ok |
| A/stl/09_Anvil_pad_small.stl | 10 x 11 x 4.4 | 9.999 | 4.399 | 0.0 | 0.0 | ok |
| A/stl/10_Latch_pull_knob.stl | 9.2 x 6.5 x 8 | 2.049 | 1.999 | 0.0 | 6.6 | ok |
| A/stl/13_Back_jaw_STANDIN.stl | 156.5 x 25.4 x 4.76 | 2.227 | 1.037 | 0.0 | 28.3 | ok |
| A/stl/14-16_Front_jaw_with_far_hook_STANDIN.stl | 130.5 x 27.95 x 9.66 | 0.449 | 0.949 | 0.0 | 35.0 | walls under 0.45 mm (0.5th percentile 0.449 mm) |
| A/stl/15_Foot_rail_STANDIN.stl | 121 x 29.96 x 12.39 | 1.478 | 1.586 | 0.0 | 60.9 | ok |
| A/stl/17_Linear_rail_MGN9_50_mm_STANDIN.stl | 50 x 9 x 6.5 | 1.502 | 2.999 | 0.0 | 0.0 | ok |
| A/stl/18_Rail_carriage_MGN9H_STANDIN.stl | 40 x 20 x 7.8 | 1.102 | 2.999 | 0.0 | 0.0 | ok |
| A/stl/21_Lever_pivot_pin_dowel_5_x_24_STANDIN.stl | 5 x 24 x 4.7 | 4.997 | 4.414 | 0.0 | 23.9 | ok |
| A/stl/22_Return_spring_cross_pin_dowel_4_x_20_STANDIN.stl | 4 x 20 x 3.7 | 3.998 | 3.411 | 0.0 | 8.0 | ok |
| A/stl/23_Link_pin_dowel_4_x_20_STANDIN.stl | 4 x 20 x 3.7 | 3.998 | 3.409 | 0.0 | 8.0 | ok |
| A/stl/28_Heat_set_insert_M3_x_5_7_rail_STANDIN.stl | 10.6 x 4.1 x 5.7 | 0.674 | 5.699 | 0.0 | 0.0 | thin walls, 0.674-0.8 mm (one extrusion line: prints, but weak) |
| A/stl/29_Heat_set_insert_M4_x_8_1_grip_stop_STANDIN.stl | 5.7 x 5.7 x 8.1 | 0.974 | 8.099 | 0.0 | 0.0 | ok |
| A/stl/30_Heat_set_insert_M4_x_8_1_jaw_STANDIN.stl | 21.7 x 5.7 x 8.1 | 0.974 | 8.099 | 0.0 | 0.0 | ok |
| A/stl/31_Cap_screw_M3_x_8_STANDIN.stl | 13 x 5.5 x 11 | 2.898 | 2.999 | 0.0 | 0.0 | ok |
| A/stl/32_Button_head_screw_M3_x_8_STANDIN.stl | 13.4 x 5.7 x 9.65 | 0.628 | 0.41 | 0.0 | 0.0 | thin walls, 0.628-0.8 mm (one extrusion line: prints, but weak) |
| A/stl/33_Cap_screw_M3_x_30_STANDIN.stl | 28 x 5.5 x 33 | 2.898 | 2.999 | 0.0 | 0.0 | tall on a small foot (ratio 6.77): brim |
| A/stl/34_Countersunk_screw_M4_x_12_STANDIN.stl | 30.96 x 8.96 x 12 | 3.898 | 0.407 | 0.0 | 0.0 | ok |
| A/stl/35_Countersunk_screw_M4_x_18_STANDIN.stl | 19.96 x 8.96 x 18 | 3.898 | 0.399 | 0.0 | 0.0 | ok |
| A/stl/36_Countersunk_screw_M4_x_30_STANDIN.stl | 8.96 x 8.96 x 30 | 3.898 | 0.428 | 0.0 | 0.0 | ok |
| A/stl/37_Set_screw_M4_x_16_grip_stop_STANDIN.stl | 3.9 x 3.9 x 16 | 3.898 | 15.999 | 0.0 | 0.0 | tall on a small foot (ratio 4.63): brim |
| A/stl/38_Hex_nut_M4_STANDIN.stl | 28.08 x 7 x 3.2 | 1.6 | 3.199 | 0.0 | 0.0 | ok |
| A/stl/44_Washer_M3_grip_stop_landing_STANDIN.stl | 7 x 7 x 0.5 | 1.898 | 0.499 | 0.0 | 0.0 | ok |
| A/stl/45_Washer_M3_foot_rail_tab_spacer_STANDIN.stl | 16 x 7 x 0.5 | 1.898 | 0.499 | 0.0 | 0.0 | ok |
| B/stl/01_Frame_fixed_grip_with_thumb_loop.stl | 187.5 x 111.1 x 31.4 | 3.007 | 2.999 | 918.3 | 1194.9 | overhang needing support 918.3 mm2 |
| B/stl/03_Return_spring_cap.stl | 9.6 x 9.6 x 12.8 | 0.134 | 0.821 | 0.0 | 32.0 | walls under 0.45 mm (0.5th percentile 0.134 mm) |
| B/stl/04_Carriage_block.stl | 31 x 28.7 x 54.59 | 2.262 | 1.598 | 0.0 | 462.0 | ok |
| B/stl/05_Latch_slide.stl | 47.2 x 12.55 x 13.45 | 1.249 | 1.264 | 0.0 | 21.3 | ok |
| B/stl/06_Latch_guide.stl | 50.9 x 14.21 x 5.65 | 1.199 | 0.999 | 0.0 | 51.8 | ok |
| B/stl/07_Push_pads_3_pads_web_one_piece.stl | 70.8 x 22.8 x 1.95 | 0.499 | 0.499 | 0.0 | 0.0 | thin walls, 0.499-0.8 mm (one extrusion line: prints, but weak) |
| B/stl/08_Anvil_pad_large_behind_the_connector.stl | 43.3 x 21 x 4.4 | 20.999 | 4.399 | 0.0 | 0.0 | ok |
| B/stl/09_Anvil_pad_small.stl | 10 x 11 x 4.4 | 9.999 | 4.399 | 0.0 | 0.0 | ok |
| B/stl/10_Latch_pull_knob.stl | 9.2 x 6.5 x 8 | 2.049 | 1.999 | 0.0 | 6.6 | ok |
| B/stl/11_Lever.stl | 168 x 29.2 x 16 | 1.999 | 1.134 | 1063.2 | 209.6 | overhang needing support 1063.2 mm2 |
| B/stl/12_Moving_grip_with_finger_loop.stl | 134.5 x 59 x 31.8 | 2.848 | 2.703 | 5156.9 | 217.2 | overhang needing support 5156.9 mm2 |
| B/stl/13_Back_jaw_STANDIN.stl | 156.5 x 25.4 x 4.76 | 2.227 | 1.037 | 0.0 | 28.3 | ok |
| B/stl/14-16_Front_jaw_with_far_hook_STANDIN.stl | 130.5 x 27.95 x 9.66 | 0.449 | 0.949 | 0.0 | 35.0 | walls under 0.45 mm (0.5th percentile 0.449 mm) |
| B/stl/15_Foot_rail_STANDIN.stl | 121 x 29.96 x 12.39 | 1.478 | 1.586 | 0.0 | 60.9 | ok |
| B/stl/17_Linear_rail_MGN9_50_mm_STANDIN.stl | 50 x 9 x 6.5 | 1.502 | 2.999 | 0.0 | 0.0 | ok |
| B/stl/18_Rail_carriage_MGN9H_STANDIN.stl | 40 x 20 x 7.8 | 1.102 | 2.999 | 0.0 | 0.0 | ok |
| B/stl/22_Return_spring_cross_pin_dowel_4_x_20_STANDIN.stl | 4 x 20 x 3.7 | 3.998 | 3.411 | 0.0 | 8.0 | ok |
| B/stl/23_Link_pin_dowel_4_x_20_STANDIN.stl | 4 x 20 x 3.7 | 3.998 | 3.409 | 0.0 | 8.0 | ok |
| B/stl/26_Grip_guide_pin_dowel_4_x_24_STANDIN.stl | 4 x 24 x 3.7 | 3.998 | 3.413 | 0.0 | 9.6 | ok |
| B/stl/27_Lever_pivot_pin_dowel_5_x_32_STANDIN.stl | 5 x 32 x 4.7 | 4.997 | 4.415 | 0.0 | 31.9 | ok |
| B/stl/28_Heat_set_insert_M3_x_5_7_rail_STANDIN.stl | 10.6 x 4.1 x 5.7 | 0.674 | 5.699 | 0.0 | 0.0 | thin walls, 0.674-0.8 mm (one extrusion line: prints, but weak) |
| B/stl/30_Heat_set_insert_M4_x_8_1_jaw_STANDIN.stl | 21.7 x 5.7 x 8.1 | 0.974 | 8.099 | 0.0 | 0.0 | ok |
| B/stl/31_Cap_screw_M3_x_8_STANDIN.stl | 13 x 5.5 x 11 | 2.898 | 2.999 | 0.0 | 0.0 | ok |
| B/stl/32_Button_head_screw_M3_x_8_STANDIN.stl | 13.4 x 5.7 x 9.65 | 0.628 | 0.41 | 0.0 | 0.0 | thin walls, 0.628-0.8 mm (one extrusion line: prints, but weak) |
| B/stl/33_Cap_screw_M3_x_30_STANDIN.stl | 28 x 5.5 x 33 | 2.898 | 2.999 | 0.0 | 0.0 | tall on a small foot (ratio 6.77): brim |
| B/stl/34_Countersunk_screw_M4_x_12_STANDIN.stl | 30.96 x 8.96 x 12 | 3.898 | 0.407 | 0.0 | 0.0 | ok |
| B/stl/35_Countersunk_screw_M4_x_18_STANDIN.stl | 19.96 x 8.96 x 18 | 3.898 | 0.399 | 0.0 | 0.0 | ok |
| B/stl/36_Countersunk_screw_M4_x_30_STANDIN.stl | 8.96 x 8.96 x 30 | 3.898 | 0.428 | 0.0 | 0.0 | ok |
| B/stl/38_Hex_nut_M4_STANDIN.stl | 28.08 x 7 x 3.2 | 1.6 | 3.199 | 0.0 | 0.0 | ok |
| B/stl/41_Heat_set_insert_M3_x_5_7_limiter_set_screw_STANDIN.stl | 4.1 x 4.1 x 5.7 | 0.674 | 5.699 | 0.0 | 0.0 | thin walls, 0.674-0.8 mm (one extrusion line: prints, but weak) |
| B/stl/42_Set_screw_M3_x_16_limiter_preload_STANDIN.stl | 2.9 x 2.9 x 16 | 2.898 | 15.999 | 0.0 | 0.0 | tall on a small foot (ratio 6.23): brim |
| B/stl/43_Spring_seat_limiter.stl | 9.2 x 9.2 x 2 | 9.196 | 1.999 | 0.0 | 0.0 | ok |
| B/stl/45_Washer_M3_foot_rail_tab_spacer_STANDIN.stl | 16 x 7 x 0.5 | 1.898 | 0.499 | 0.0 | 0.0 | ok |
| gauge/stl/gap_gauge_18.00.stl | 18 x 85 x 12 | 0.962 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_18.25.stl | 18.25 x 85 x 12 | 0.981 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_18.50.stl | 18.5 x 85 x 12 | 0.925 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_18.75.stl | 18.75 x 85 x 12 | 0.925 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_19.00.stl | 19 x 85 x 12 | 0.936 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_19.25.stl | 19.25 x 85 x 12 | 0.925 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_19.50.stl | 19.5 x 85 x 12 | 0.928 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_19.75.stl | 19.75 x 85 x 12 | 0.924 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_20.00.stl | 20 x 85 x 12 | 0.966 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_20.25.stl | 20.25 x 85 x 12 | 0.949 | 3.999 | 0.0 | 23.2 | ok |
| gauge/stl/gap_gauge_20.50.stl | 20.5 x 85 x 12 | 0.961 | 3.999 | 0.0 | 23.2 | ok |
