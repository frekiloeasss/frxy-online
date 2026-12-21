# Native Python 2.7 world adapter. Only authored adapters, never remote code, execute.
import math
import sys
import weakref
import time
from local_battle_sync import HeroSync, DOCS

try:
    STRING = (basestring,)
    INTEGER = (int, long)
except NameError:
    STRING = (str, bytes)
    INTEGER = (int,)

# Generated only from this build's local script inventory; never from a peer.
# Inventory SHA256: fa0694b5ab2325443be04e93791ed7b1975076b5067e4336c9aaff1a103b994e
# Packages and ui_templates are excluded. Numeric module segments are valid.
GAME_DATA_MODULE_CATALOG = frozenset((
    'client_data.FashionConfig',
    'client_data.GUIDef',
    'client_data.GameWorldData',
    'client_data.MusicConst',
    'client_data.TouchConfig',
    'client_data.UIData',
    'client_data.UIDataV2',
    'client_data.UIDefV2',
    'client_data.UIEventV2',
    'client_data.UIMsgDef',
    'client_data.acti_6th_dm_data',
    'client_data.acti_6th_main_chat_data',
    'client_data.acti_6th_pre_question_data',
    'client_data.acti_6th_pre_school_data',
    'client_data.acti_6th_xwm_chat_data',
    'client_data.acti_anniv_2023_game_different_data',
    'client_data.acti_anniv_2023_game_hero_data',
    'client_data.acti_anniv_2023_game_puzzle_data',
    'client_data.acti_anniv_2023_interview_config_data',
    'client_data.acti_anniv_2023_lottery_reward_data',
    'client_data.acti_avg_char_res_data',
    'client_data.acti_avg_ui_style_data',
    'client_data.acti_calendar_data',
    'client_data.acti_cutebattle_monitor_avg_note_data',
    'client_data.acti_cutebattle_monitor_tip_data',
    'client_data.acti_question_answer_data',
    'client_data.activity_2021_client_data',
    'client_data.activity_poster_data',
    'client_data.activity_special_data',
    'client_data.activity_tab_base_client_data',
    'client_data.activity_task_client_data',
    'client_data.activity_task_generate_client_data',
    'client_data.additional_kerning_data',
    'client_data.android_screen_adapt_data',
    'client_data.battle_33_handbook_card_info_data',
    'client_data.battle_33_handbook_card_skill_data',
    'client_data.battle_33_handbook_card_type_data',
    'client_data.battle_33_handbook_price_data',
    'client_data.battle_33_handbook_talent_data',
    'client_data.battle_33_loading_tips_data',
    'client_data.battle_dye_change_data',
    'client_data.battle_plot_dialog_data',
    'client_data.battle_pop_skill_intro_data',
    'client_data.battle_ui_skin_data',
    'client_data.battlepass_box_reward_show_data',
    'client_data.battlepass_box_reward_show_data_h52',
    'client_data.battlepass_box_reward_show_data_h52ea',
    'client_data.battlepass_box_reward_show_data_h52naxx2gb',
    'client_data.battlepass_buy_introduce_data',
    'client_data.battlepass_purchase_value_data',
    'client_data.beginner_data_list',
    'client_data.bind_cpu_model_data',
    'client_data.camera.back_camera_data',
    'client_data.camera.battle_camera_param_data',
    'client_data.camera.boss_camera_param_data',
    'client_data.camera.camera_config',
    'client_data.camera.config_battle_camera',
    'client_data.camera.maincity_camera_data',
    'client_data.camera.topview_camera_data',
    'client_data.cartoon_chapter_brothers_data',
    'client_data.cartoon_chapter_data',
    'client_data.chicken_dinner_room_sfx_data',
    'client_data.cinematic_player_model_scale',
    'client_data.city_poster_board_base_data',
    'client_data.city_poster_board_data',
    'client_data.client_const_data',
    'client_data.client_version',
    'client_data.common_loading_data',
    'client_data.compliance_shield_data',
    'client_data.const_ab_test',
    'client_data.const_battle_preload',
    'client_data.const_cue',
    'client_data.const_local_z_order',
    'client_data.const_tips',
    'client_data.const_vo',
    'client_data.create_role_camera',
    'client_data.csb_ref_data',
    'client_data.currency_data',
    'client_data.dev_server_data',
    'client_data.ets_sub_graph_data',
    'client_data.fashion_biography_base_data',
    'client_data.fashion_biography_data',
    'client_data.fashion_cue_replace_data',
    'client_data.fashion_quality_data',
    'client_data.fashion_skill_constant_data',
    'client_data.fashion_skill_data',
    'client_data.find_hero_desc_data',
    'client_data.find_hero_question_data',
    'client_data.find_hero_view_data',
    'client_data.font_color_data',
    'client_data.font_config_data',
    'client_data.guide_rule_data',
    'client_data.handbook_newbie_task_data',
    'client_data.handbook_packs_data',
    'client_data.hero_advanced_strategy_tips_data',
    'client_data.hero_archives_data',
    'client_data.hero_biography_base_data',
    'client_data.hero_biography_data',
    'client_data.hero_inform_prob_data',
    'client_data.hero_inform_tips_data',
    'client_data.hero_main_data',
    'client_data.hero_pass_client_gift_data',
    'client_data.hero_pass_client_price_data',
    'client_data.hero_score_data',
    'client_data.hero_strategy_prob_data',
    'client_data.hero_strategy_tips_data',
    'client_data.highlight_conf_data',
    'client_data.home_builder_base_data',
    'client_data.home_builder_data',
    'client_data.item_goto_data',
    'client_data.jd_poster_data',
    'client_data.latest_game_mode_data',
    'client_data.lens_flare_data',
    'client_data.loading_const',
    'client_data.mall_danmu_base_data',
    'client_data.mall_danmu_data',
    'client_data.menu_prepare_model_info_data',
    'client_data.monster_threat_config_data',
    'client_data.newbie_acti_config',
    'client_data.newbie_acti_config_2023',
    'client_data.newbie_acti_config_v1',
    'client_data.newbie_niudanji_view_data',
    'client_data.newbie_text_data',
    'client_data.newbie_tutorial_head_tip_data',
    'client_data.newyear_wish_history_data',
    'client_data.novice_2023_tip_data',
    'client_data.open_system_info',
    'client_data.pad_chat_character_data',
    'client_data.piexinfo',
    'client_data.plist_data',
    'client_data.plist_ref_data',
    'client_data.poker_activity_client_data',
    'client_data.poker_activity_data',
    'client_data.poker_activity_notice_content_data',
    'client_data.poker_activity_tab_client_data',
    'client_data.poker_activity_tab_data',
    'client_data.poker_atk_sfx_item_client_data',
    'client_data.poker_avg_info_data',
    'client_data.poker_banner_base_data',
    'client_data.poker_banner_data',
    'client_data.poker_card_back_item_client_data',
    'client_data.poker_confidentiality_agreement_test_data',
    'client_data.poker_emotion_item_client_data',
    'client_data.poker_head_icon_frame_item_client_data',
    'client_data.poker_head_icon_item_client_data',
    'client_data.poker_mall_recommend_data',
    'client_data.poker_misc_item_client_data',
    'client_data.poker_money_client_data',
    'client_data.poker_pack_item_client_data',
    'client_data.poker_player_item_client_data',
    'client_data.poker_quick_bluff_data',
    'client_data.poker_quick_chat_data',
    'client_data.poker_rule_data',
    'client_data.poker_scene_item_client_data',
    'client_data.poker_table_item_client_data',
    'client_data.poker_task_cleint_data',
    'client_data.poker_task_data',
    'client_data.poker_teaching_video_data',
    'client_data.pop_questionnaire_data',
    'client_data.preload.audio',
    'client_data.preload.cue',
    'client_data.preload.effect',
    'client_data.preload.model',
    'client_data.project_info',
    'client_data.qualify_reward_show_const',
    'client_data.relate_model_data',
    'client_data.result_settlement_highlight',
    'client_data.result_settlement_highlight_Controller',
    'client_data.rule_data',
    'client_data.share_body_data',
    'client_data.share_rank_achieve_data',
    'client_data.share_rank_qualify_data',
    'client_data.share_txt_data',
    'client_data.share_win_lose_streak_data',
    'client_data.skill_button_adjust_data',
    'client_data.sync_pve_ids',
    'client_data.task_2021_client_data',
    'client_data.threeD_dialog_data',
    'client_data.trans_agreement_data',
    'client_data.ui_audio.ui_audio_data',
    'client_data.ui_bgm_data',
    'client_data.ui_font_size_data',
    'client_data.ui_goto_data',
    'client_data.ui_plist_data.poker_plist_battle_blood',
    'client_data.ui_plist_data.v1_icons_loading_motion_highlight_hl_img',
    'client_data.ui_plist_data.v1_layer_battle',
    'client_data.ui_plist_data.v1_plist_105_105003',
    'client_data.ui_plist_data.v1_plist_116_116004',
    'client_data.ui_plist_data.v1_plist_129_129003',
    'client_data.ui_plist_data.v1_plist_130_130003',
    'client_data.ui_plist_data.v1_plist_139_139003',
    'client_data.ui_plist_data.v1_plist_17_17005',
    'client_data.ui_plist_data.v1_plist_33_33007',
    'client_data.ui_plist_data.v1_plist_35_35006',
    'client_data.ui_plist_data.v1_plist_40_40005',
    'client_data.ui_plist_data.v1_plist_66_66003',
    'client_data.ui_plist_data.v1_plist_66_66004',
    'client_data.ui_plist_data.v1_plist_80_80003',
    'client_data.ui_plist_data.v1_plist_82_82004',
    'client_data.ui_plist_data.v1_plist_92_92003',
    'client_data.ui_plist_data.v1_plist_95_95004',
    'client_data.ui_plist_data.v1_plist_96_96003',
    'client_data.ui_plist_data.v1_plist_battle_3rdanniversary',
    'client_data.ui_plist_data.v1_plist_battle_blood_1280',
    'client_data.ui_plist_data.v1_plist_battle_blood_1920',
    'client_data.ui_plist_data.v1_plist_battle_common1',
    'client_data.ui_plist_data.v1_plist_battle_common2',
    'client_data.ui_plist_data.v1_plist_battle_common3',
    'client_data.ui_plist_data.v1_plist_battle_common4',
    'client_data.ui_plist_data.v1_plist_battle_common5',
    'client_data.ui_plist_data.v1_plist_battle_common6',
    'client_data.ui_plist_data.v1_plist_battle_common7',
    'client_data.ui_plist_data.v1_plist_battle_common8',
    'client_data.ui_plist_data.v1_plist_battle_common9',
    'client_data.ui_plist_data.v1_plist_battle_eliminate0',
    'client_data.ui_plist_data.v1_plist_battle_eliminate1',
    'client_data.ui_plist_data.v1_plist_battle_eliminate2',
    'client_data.ui_plist_data.v1_plist_battle_expression',
    'client_data.ui_plist_data.v1_plist_battle_fx1',
    'client_data.ui_plist_data.v1_plist_battle_fx2',
    'client_data.ui_plist_data.v1_plist_battle_fx_up',
    'client_data.ui_plist_data.v1_plist_battle_herohead0',
    'client_data.ui_plist_data.v1_plist_battle_herohead1',
    'client_data.ui_plist_data.v1_plist_battle_icon_00008_00008',
    'client_data.ui_plist_data.v1_plist_battle_icon_00010_00010',
    'client_data.ui_plist_data.v1_plist_battle_icon_00011_00011',
    'client_data.ui_plist_data.v1_plist_battle_icon_00012_00012',
    'client_data.ui_plist_data.v1_plist_battle_icon_00013_00013',
    'client_data.ui_plist_data.v1_plist_battle_icon_00014_00014',
    'client_data.ui_plist_data.v1_plist_battle_icon_00015_00015',
    'client_data.ui_plist_data.v1_plist_battle_icon_00016_00016',
    'client_data.ui_plist_data.v1_plist_battle_icon_00017_00017',
    'client_data.ui_plist_data.v1_plist_battle_icon_00018_00018',
    'client_data.ui_plist_data.v1_plist_battle_icon_00019_00019',
    'client_data.ui_plist_data.v1_plist_battle_icon_00020_00020',
    'client_data.ui_plist_data.v1_plist_battle_icon_00021_00021',
    'client_data.ui_plist_data.v1_plist_battle_icon_00022_00022',
    'client_data.ui_plist_data.v1_plist_battle_icon_00023_00023',
    'client_data.ui_plist_data.v1_plist_battle_icon_00024_00024',
    'client_data.ui_plist_data.v1_plist_battle_icon_00025_00025',
    'client_data.ui_plist_data.v1_plist_battle_icon_00026_00026',
    'client_data.ui_plist_data.v1_plist_battle_icon_00027_00027',
    'client_data.ui_plist_data.v1_plist_battle_icon_00028_00028',
    'client_data.ui_plist_data.v1_plist_battle_icon_00029_00029',
    'client_data.ui_plist_data.v1_plist_battle_icon_00030_00030',
    'client_data.ui_plist_data.v1_plist_battle_icon_00031_00031',
    'client_data.ui_plist_data.v1_plist_battle_icon_00032_00032',
    'client_data.ui_plist_data.v1_plist_battle_icon_00033_00033',
    'client_data.ui_plist_data.v1_plist_battle_icon_00034_00034',
    'client_data.ui_plist_data.v1_plist_battle_icon_00035_00035',
    'client_data.ui_plist_data.v1_plist_battle_icon_00036_00036',
    'client_data.ui_plist_data.v1_plist_battle_icon_00037_00037',
    'client_data.ui_plist_data.v1_plist_battle_icon_00038_00038',
    'client_data.ui_plist_data.v1_plist_battle_icon_00039_00039',
    'client_data.ui_plist_data.v1_plist_battle_icon_00040_00040',
    'client_data.ui_plist_data.v1_plist_battle_icon_00041_00041',
    'client_data.ui_plist_data.v1_plist_battle_icon_00042_00042',
    'client_data.ui_plist_data.v1_plist_battle_icon_00043_00043',
    'client_data.ui_plist_data.v1_plist_battle_icon_00044_00044',
    'client_data.ui_plist_data.v1_plist_battle_icon_00045_00045',
    'client_data.ui_plist_data.v1_plist_battle_icon_00046_00046',
    'client_data.ui_plist_data.v1_plist_battle_icon_00047_00047',
    'client_data.ui_plist_data.v1_plist_battle_icon_00048_00048',
    'client_data.ui_plist_data.v1_plist_battle_icon_00049_00049',
    'client_data.ui_plist_data.v1_plist_battle_icon_00050_00050',
    'client_data.ui_plist_data.v1_plist_battle_icon_00051_00051',
    'client_data.ui_plist_data.v1_plist_battle_icon_00052_00052',
    'client_data.ui_plist_data.v1_plist_battle_icon_00053_00053',
    'client_data.ui_plist_data.v1_plist_battle_icon_00054_00054',
    'client_data.ui_plist_data.v1_plist_battle_icon_00055_00055',
    'client_data.ui_plist_data.v1_plist_battle_icon_00056_00056',
    'client_data.ui_plist_data.v1_plist_battle_icon_00057_00057',
    'client_data.ui_plist_data.v1_plist_battle_icon_00058_00058',
    'client_data.ui_plist_data.v1_plist_battle_icon_00059_00059',
    'client_data.ui_plist_data.v1_plist_battle_icon_00060_00060',
    'client_data.ui_plist_data.v1_plist_battle_icon_00061_00061',
    'client_data.ui_plist_data.v1_plist_battle_icon_00062_00062',
    'client_data.ui_plist_data.v1_plist_battle_icon_00063_00063',
    'client_data.ui_plist_data.v1_plist_battle_icon_00064_00064',
    'client_data.ui_plist_data.v1_plist_battle_icon_00065_00065',
    'client_data.ui_plist_data.v1_plist_battle_icon_00066_00066',
    'client_data.ui_plist_data.v1_plist_battle_icon_00067_00067',
    'client_data.ui_plist_data.v1_plist_battle_icon_00068_00068',
    'client_data.ui_plist_data.v1_plist_battle_icon_00069_00069',
    'client_data.ui_plist_data.v1_plist_battle_icon_00070_00070',
    'client_data.ui_plist_data.v1_plist_battle_icon_00071_00071',
    'client_data.ui_plist_data.v1_plist_battle_icon_00072_00072',
    'client_data.ui_plist_data.v1_plist_battle_icon_00073_00073',
    'client_data.ui_plist_data.v1_plist_battle_icon_00074_00074',
    'client_data.ui_plist_data.v1_plist_battle_icon_00075_00075',
    'client_data.ui_plist_data.v1_plist_battle_icon_00076_00076',
    'client_data.ui_plist_data.v1_plist_battle_icon_00077_00077',
    'client_data.ui_plist_data.v1_plist_battle_icon_00078_00078',
    'client_data.ui_plist_data.v1_plist_battle_icon_00079_00079',
    'client_data.ui_plist_data.v1_plist_battle_icon_00080_00080',
    'client_data.ui_plist_data.v1_plist_battle_icon_00081_00081',
    'client_data.ui_plist_data.v1_plist_battle_icon_00082_00082',
    'client_data.ui_plist_data.v1_plist_battle_icon_00083_00083',
    'client_data.ui_plist_data.v1_plist_battle_icon_00084_00084',
    'client_data.ui_plist_data.v1_plist_battle_icon_00085_00085',
    'client_data.ui_plist_data.v1_plist_battle_icon_00086_00086',
    'client_data.ui_plist_data.v1_plist_battle_icon_00087_00087',
    'client_data.ui_plist_data.v1_plist_battle_icon_00092_00092',
    'client_data.ui_plist_data.v1_plist_battle_icon_00093_00093',
    'client_data.ui_plist_data.v1_plist_battle_icon_00094_00094',
    'client_data.ui_plist_data.v1_plist_battle_icon_00095_00095',
    'client_data.ui_plist_data.v1_plist_battle_icon_00096_00096',
    'client_data.ui_plist_data.v1_plist_battle_icon_00097_00097',
    'client_data.ui_plist_data.v1_plist_battle_icon_00098_00098',
    'client_data.ui_plist_data.v1_plist_battle_icon_00099_00099',
    'client_data.ui_plist_data.v1_plist_battle_icon_00100_00100',
    'client_data.ui_plist_data.v1_plist_battle_icon_00101_00101',
    'client_data.ui_plist_data.v1_plist_battle_icon_00102_00102',
    'client_data.ui_plist_data.v1_plist_battle_icon_00103_00103',
    'client_data.ui_plist_data.v1_plist_battle_icon_00104_00104',
    'client_data.ui_plist_data.v1_plist_battle_icon_00105_00105',
    'client_data.ui_plist_data.v1_plist_battle_icon_00106_00106',
    'client_data.ui_plist_data.v1_plist_battle_icon_00107_00107',
    'client_data.ui_plist_data.v1_plist_battle_icon_00108_00108',
    'client_data.ui_plist_data.v1_plist_battle_icon_00109_00109',
    'client_data.ui_plist_data.v1_plist_battle_icon_00110_00110',
    'client_data.ui_plist_data.v1_plist_battle_icon_00112_00112',
    'client_data.ui_plist_data.v1_plist_battle_icon_00113_00113',
    'client_data.ui_plist_data.v1_plist_battle_icon_00114_00114',
    'client_data.ui_plist_data.v1_plist_battle_icon_00115_00115',
    'client_data.ui_plist_data.v1_plist_battle_icon_00116_00116',
    'client_data.ui_plist_data.v1_plist_battle_icon_00117_00117',
    'client_data.ui_plist_data.v1_plist_battle_icon_00119_00119',
    'client_data.ui_plist_data.v1_plist_battle_icon_00122_00122',
    'client_data.ui_plist_data.v1_plist_battle_icon_00124_00124',
    'client_data.ui_plist_data.v1_plist_battle_icon_00125_00125',
    'client_data.ui_plist_data.v1_plist_battle_icon_00129_00129',
    'client_data.ui_plist_data.v1_plist_battle_icon_00130_00130',
    'client_data.ui_plist_data.v1_plist_battle_icon_00131_00131',
    'client_data.ui_plist_data.v1_plist_battle_icon_00132_00132',
    'client_data.ui_plist_data.v1_plist_battle_icon_00133_00133',
    'client_data.ui_plist_data.v1_plist_battle_icon_00134_00134',
    'client_data.ui_plist_data.v1_plist_battle_icon_00135_00135',
    'client_data.ui_plist_data.v1_plist_battle_icon_00136_00136',
    'client_data.ui_plist_data.v1_plist_battle_icon_00139_00139',
    'client_data.ui_plist_data.v1_plist_battle_icon_00140_00140',
    'client_data.ui_plist_data.v1_plist_battle_icon_00141_00141',
    'client_data.ui_plist_data.v1_plist_battle_icon_00142_00142',
    'client_data.ui_plist_data.v1_plist_battle_icon_00143_00143',
    'client_data.ui_plist_data.v1_plist_battle_icon_00144_00144',
    'client_data.ui_plist_data.v1_plist_battle_icon_00145_00145',
    'client_data.ui_plist_data.v1_plist_battle_icon_00146_00146',
    'client_data.ui_plist_data.v1_plist_battle_icon_00149_00149',
    'client_data.ui_plist_data.v1_plist_battle_icon_00150_00150',
    'client_data.ui_plist_data.v1_plist_battle_icon_00151_00151',
    'client_data.ui_plist_data.v1_plist_battle_icon_00152_00152',
    'client_data.ui_plist_data.v1_plist_battle_icon_00241_00241',
    'client_data.ui_plist_data.v1_plist_battle_icon_11007_11007',
    'client_data.ui_plist_data.v1_plist_battle_icon_11107_11107',
    'client_data.ui_plist_data.v1_plist_battle_talent',
    'client_data.ui_plist_data.v1_plist_battlepass',
    'client_data.ui_plist_data.v1_plist_city_common0',
    'client_data.ui_plist_data.v1_plist_city_guide0',
    'client_data.ui_plist_data.v1_plist_city_hero0',
    'client_data.ui_plist_data.v1_plist_city_place0',
    'client_data.ui_plist_data.v1_plist_city_qualifier0',
    'client_data.ui_plist_data.v1_plist_city_rank0',
    'client_data.ui_plist_data.v1_plist_city_result0',
    'client_data.ui_plist_data.v1_plist_city_result2',
    'client_data.ui_plist_data.v1_plist_city_result_love2021',
    'client_data.ui_plist_data.v1_plist_city_share0',
    'client_data.ui_plist_data.v1_plist_city_share1',
    'client_data.ui_plist_data.v1_plist_city_share_0',
    'client_data.ui_plist_data.v1_plist_city_vip0',
    'client_data.ui_plist_data.v1_plist_fx_battle_skill',
    'client_data.ui_plist_data.v1_plist_fx_click',
    'client_data.ui_plist_data.v1_plist_fx_rewardnew',
    'client_data.ui_plist_data.v1_plist_global_bg0',
    'client_data.ui_plist_data.v1_plist_global_button1',
    'client_data.ui_plist_data.v1_plist_global_equip',
    'client_data.ui_plist_data.v1_plist_global_equip0',
    'client_data.ui_plist_data.v1_plist_global_equip1',
    'client_data.ui_plist_data.v1_plist_global_icon_hero_bp',
    'client_data.ui_plist_data.v1_plist_global_img0',
    'client_data.ui_plist_data.v1_plist_global_record0',
    'client_data.ui_plist_data.v1_plist_shop_package',
    'client_data.ui_plist_data.v1_simui_battle_blood_1280',
    'client_data.ui_plist_data.v1_simui_battle_blood_1920',
    'client_data.ui_plist_data.v1_simui_battle_skill1280_00021',
    'client_data.ui_plist_data.v1_simui_battle_skill1280_00021_1',
    'client_data.ui_plist_data.v1_simui_battle_skill1920_00021',
    'client_data.ui_plist_data.v1_simui_battle_skill1920_00021_1',
    'client_data.ui_plist_data.v1_simui_battle_teammateinfo1280',
    'client_data.ui_plist_data.v1_simui_battle_teammateinfo1920',
    'client_data.ui_plist_data.v1_simui_blood_eyelarge',
    'client_data.ui_plist_data.v1_simui_blood_eyesmall',
    'client_data.ui_plist_data.v1_simui_blood_herolarge',
    'client_data.ui_plist_data.v1_simui_blood_herosmall',
    'client_data.ui_plist_data.v1_simui_blood_otherlarge',
    'client_data.ui_plist_data.v1_simui_blood_othersmall',
    'client_data.ui_plist_data.v1_simui_blood_redbg_1280',
    'client_data.ui_plist_data.v1_simui_blood_redbg_1920',
    'client_data.ui_plist_data.v1_simui_blood_storagelarge',
    'client_data.ui_plist_data.v1_simui_blood_storagesmall',
    'client_data.ui_plist_data.v2_plist_common_btn',
    'client_data.ui_plist_data.v2_plist_common_btn0',
    'client_data.ui_plist_data.v2_plist_common_img',
    'client_data.ui_plist_data.v2_plist_system_activity',
    'client_data.ui_plist_data.v2_plist_system_activity2',
    'client_data.ui_plist_data.v2_plist_system_battlepass',
    'client_data.ui_plist_data.v2_plist_system_entry',
    'client_data.ui_plist_data.v2_plist_system_entry0',
    'client_data.ui_plist_data.v2_plist_system_friend',
    'client_data.ui_plist_data.v2_plist_system_guide',
    'client_data.ui_plist_data.v2_plist_system_guide0',
    'client_data.ui_plist_data.v2_plist_system_home',
    'client_data.ui_plist_data.v2_plist_system_home0',
    'client_data.ui_plist_data.v2_plist_system_homeclassic',
    'client_data.ui_plist_data.v2_plist_system_lovestar',
    'client_data.ui_plist_data.v2_plist_system_mail',
    'client_data.ui_plist_data.v2_plist_system_menu_album',
    'client_data.ui_plist_data.v2_plist_system_menu_hero',
    'client_data.ui_plist_data.v2_plist_system_menu_hero2',
    'client_data.ui_plist_data.v2_plist_system_menu_prepare',
    'client_data.ui_plist_data.v2_plist_system_menu_rank',
    'client_data.ui_plist_data.v2_plist_system_menu_rune',
    'client_data.ui_plist_data.v2_plist_system_recharge',
    'client_data.ui_plist_data.v2_plist_system_result',
    'client_data.ui_plist_data.v2_plist_system_result2',
    'client_data.ui_plist_data.v2_plist_system_select',
    'client_data.ui_plist_data.v2_plist_system_setting',
    'client_data.ui_plist_data.v2_plist_system_space',
    'client_data.ui_plist_data.v2_plist_system_space0',
    'client_data.ui_plist_data.v2_plist_system_submenu_contest',
    'client_data.ui_plist_data.v2_plist_system_submenu_live',
    'client_data.ui_plist_data.v2_plist_system_submenu_map',
    'client_data.ui_plist_data.v2_plist_system_submenu_recharge',
    'client_data.ui_plist_data.v2_plist_system_submenu_team',
    'client_data.ui_plist_data.v2_plist_system_watch',
    'client_data.ui_plist_data.v2_plist_system_wish',
    'client_data.ui_plist_data.v3_cyberpunk_plist_system_home',
    'client_data.ui_plist_data.v3_layer_fx_fashion',
    'client_data.ui_plist_data.v3_newyear_plist_system_home',
    'client_data.ui_plist_data.v3_plist_fx_acti_banquet_bg',
    'client_data.ui_plist_data.v3_plist_fx_fashion',
    'client_data.ui_plist_data.v3_plist_fx_loading',
    'client_data.ui_plist_data.v3_plist_fx_player_head',
    'client_data.ui_plist_data.v3_plist_fx_result',
    'client_data.ui_plist_data.v3_plist_system_acti',
    'client_data.ui_plist_data.v3_plist_system_acti2',
    'client_data.ui_plist_data.v3_plist_system_acti3',
    'client_data.ui_plist_data.v3_plist_system_acti_avg',
    'client_data.ui_plist_data.v3_plist_system_acti_savebox',
    'client_data.ui_plist_data.v3_plist_system_acti_savebox2',
    'client_data.ui_plist_data.v3_plist_system_acti_workshop',
    'client_data.ui_plist_data.v3_plist_system_battle_eliminate',
    'client_data.ui_plist_data.v3_plist_system_battle_eliminate2',
    'client_data.ui_plist_data.v3_plist_system_battle_talent',
    'client_data.ui_plist_data.v3_plist_system_battlepass',
    'client_data.ui_plist_data.v3_plist_system_battlepass2',
    'client_data.ui_plist_data.v3_plist_system_corps',
    'client_data.ui_plist_data.v3_plist_system_corps_2',
    'client_data.ui_plist_data.v3_plist_system_entry_lesson',
    'client_data.ui_plist_data.v3_plist_system_entry_list',
    'client_data.ui_plist_data.v3_plist_system_entry_match',
    'client_data.ui_plist_data.v3_plist_system_entry_quarfier',
    'client_data.ui_plist_data.v3_plist_system_entry_team',
    'client_data.ui_plist_data.v3_plist_system_friend',
    'client_data.ui_plist_data.v3_plist_system_guide',
    'client_data.ui_plist_data.v3_plist_system_guide_mac',
    'client_data.ui_plist_data.v3_plist_system_handbook',
    'client_data.ui_plist_data.v3_plist_system_home',
    'client_data.ui_plist_data.v3_plist_system_home_match',
    'client_data.ui_plist_data.v3_plist_system_leisure',
    'client_data.ui_plist_data.v3_plist_system_leisure2',
    'client_data.ui_plist_data.v3_plist_system_leisure3',
    'client_data.ui_plist_data.v3_plist_system_leisure_3',
    'client_data.ui_plist_data.v3_plist_system_levelup',
    'client_data.ui_plist_data.v3_plist_system_loading',
    'client_data.ui_plist_data.v3_plist_system_login',
    'client_data.ui_plist_data.v3_plist_system_mail',
    'client_data.ui_plist_data.v3_plist_system_menu_album',
    'client_data.ui_plist_data.v3_plist_system_menu_bag_letter',
    'client_data.ui_plist_data.v3_plist_system_menu_bag_letter2',
    'client_data.ui_plist_data.v3_plist_system_menu_hero',
    'client_data.ui_plist_data.v3_plist_system_menu_hero_main',
    'client_data.ui_plist_data.v3_plist_system_menu_hero_mzsh',
    'client_data.ui_plist_data.v3_plist_system_menu_hero_mzsh_2',
    'client_data.ui_plist_data.v3_plist_system_menu_hero_train',
    'client_data.ui_plist_data.v3_plist_system_menu_prepare',
    'client_data.ui_plist_data.v3_plist_system_menu_rune',
    'client_data.ui_plist_data.v3_plist_system_mode_defence',
    'client_data.ui_plist_data.v3_plist_system_mode_defence2',
    'client_data.ui_plist_data.v3_plist_system_mode_defence3',
    'client_data.ui_plist_data.v3_plist_system_newbie',
    'client_data.ui_plist_data.v3_plist_system_pet',
    'client_data.ui_plist_data.v3_plist_system_qualifier',
    'client_data.ui_plist_data.v3_plist_system_quarfier_bp',
    'client_data.ui_plist_data.v3_plist_system_rank',
    'client_data.ui_plist_data.v3_plist_system_recharge',
    'client_data.ui_plist_data.v3_plist_system_result',
    'client_data.ui_plist_data.v3_plist_system_select',
    'client_data.ui_plist_data.v3_plist_system_select2',
    'client_data.ui_plist_data.v3_plist_system_setting',
    'client_data.ui_plist_data.v3_plist_system_space',
    'client_data.ui_plist_data.v3_plist_system_submenu_cartoon',
    'client_data.ui_plist_data.v3_plist_system_submenu_contest',
    'client_data.ui_plist_data.v3_plist_system_submenu_decorate',
    'client_data.ui_plist_data.v3_plist_system_submenu_ipad',
    'client_data.ui_plist_data.v3_plist_system_submenu_recharge',
    'client_data.ui_plist_data.v3_plist_system_submenu_recharge2',
    'client_data.ui_plist_data.v3_plist_system_submenu_team',
    'client_data.ui_plist_data.v3_plist_system_submenu_title',
    'client_data.ui_plist_data.v3_plist_system_submenu_transfer',
    'client_data.ui_plist_data.v3_plist_system_submenu_watch',
    'client_data.ui_plist_data.v3_plist_system_vip',
    'client_data.ui_plist_data.v3_railgun_plist_system_home',
    'client_data.ui_plist_data.v3_seaside_plist_system_home',
    'client_data.ui_resolution_data',
    'client_data.ui_scripts.poker.achievement_detail_pop',
    'client_data.ui_scripts.poker.achievement_main',
    'client_data.ui_scripts.poker.achievement_score_pop',
    'client_data.ui_scripts.poker.bag_main',
    'client_data.ui_scripts.poker.bag_pop_detail',
    'client_data.ui_scripts.poker.bag_pop_number',
    'client_data.ui_scripts.poker.bag_tip',
    'client_data.ui_scripts.poker.battle_guide',
    'client_data.ui_scripts.poker.battle_loading',
    'client_data.ui_scripts.poker.battlefield_left_placer',
    'client_data.ui_scripts.poker.battlefield_pvp_main',
    'client_data.ui_scripts.poker.battlefield_pvp_right',
    'client_data.ui_scripts.poker.battlefield_right_placer',
    'client_data.ui_scripts.poker.battlefield_shop_pop',
    'client_data.ui_scripts.poker.battlefield_skill',
    'client_data.ui_scripts.poker.beginner_active',
    'client_data.ui_scripts.poker.beginner_inbattle_pattern',
    'client_data.ui_scripts.poker.beginner_inbattle_video',
    'client_data.ui_scripts.poker.beginner_lvup',
    'client_data.ui_scripts.poker.beginner_main',
    'client_data.ui_scripts.poker.beginner_signin',
    'client_data.ui_scripts.poker.beginner_tap',
    'client_data.ui_scripts.poker.booth_main',
    'client_data.ui_scripts.poker.booth_main_card',
    'client_data.ui_scripts.poker.booth_main_face',
    'client_data.ui_scripts.poker.booth_main_role',
    'client_data.ui_scripts.poker.booth_main_table',
    'client_data.ui_scripts.poker.booth_main_table_item',
    'client_data.ui_scripts.poker.booth_pop_buy',
    'client_data.ui_scripts.poker.booth_table_fashion',
    'client_data.ui_scripts.poker.common_battle_text',
    'client_data.ui_scripts.poker.common_btn_list1',
    'client_data.ui_scripts.poker.common_btn_list2',
    'client_data.ui_scripts.poker.common_btn_list3',
    'client_data.ui_scripts.poker.common_btn_list4',
    'client_data.ui_scripts.poker.common_button',
    'client_data.ui_scripts.poker.common_buy_tip',
    'client_data.ui_scripts.poker.common_card',
    'client_data.ui_scripts.poker.common_club_head',
    'client_data.ui_scripts.poker.common_dan_pop',
    'client_data.ui_scripts.poker.common_gender',
    'client_data.ui_scripts.poker.common_head',
    'client_data.ui_scripts.poker.common_head_player',
    'client_data.ui_scripts.poker.common_list_add',
    'client_data.ui_scripts.poker.common_list_apply',
    'client_data.ui_scripts.poker.common_list_firend_long',
    'client_data.ui_scripts.poker.common_list_friends',
    'client_data.ui_scripts.poker.common_list_invite',
    'client_data.ui_scripts.poker.common_money_tip',
    'client_data.ui_scripts.poker.common_numeric_key',
    'client_data.ui_scripts.poker.common_poker_pop_confirm',
    'client_data.ui_scripts.poker.common_poker_pop_tutorial',
    'client_data.ui_scripts.poker.common_poker_rule',
    'client_data.ui_scripts.poker.common_pop',
    'client_data.ui_scripts.poker.common_pop_big',
    'client_data.ui_scripts.poker.common_pop_illustrate',
    'client_data.ui_scripts.poker.common_pulldown',
    'client_data.ui_scripts.poker.common_pulldown_2',
    'client_data.ui_scripts.poker.common_redpoint',
    'client_data.ui_scripts.poker.common_reward',
    'client_data.ui_scripts.poker.common_reward_details',
    'client_data.ui_scripts.poker.common_reward_pop',
    'client_data.ui_scripts.poker.common_role_head',
    'client_data.ui_scripts.poker.common_tab_left',
    'client_data.ui_scripts.poker.common_tab_top',
    'client_data.ui_scripts.poker.common_tap',
    'client_data.ui_scripts.poker.common_tap2',
    'client_data.ui_scripts.poker.common_tips',
    'client_data.ui_scripts.poker.common_tips2',
    'client_data.ui_scripts.poker.common_tips3',
    'client_data.ui_scripts.poker.common_toggle',
    'client_data.ui_scripts.poker.common_top_temporarily',
    'client_data.ui_scripts.poker.corps_mail_down',
    'client_data.ui_scripts.poker.corps_mail_envelop_join',
    'client_data.ui_scripts.poker.corps_mail_envelop_levelup',
    'client_data.ui_scripts.poker.corps_mail_join',
    'client_data.ui_scripts.poker.corps_mail_levelup',
    'client_data.ui_scripts.poker.corps_mail_quit',
    'client_data.ui_scripts.poker.corps_mail_up',
    'client_data.ui_scripts.poker.daily_paper_pop',
    'client_data.ui_scripts.poker.fx_beginner_lvup_day',
    'client_data.ui_scripts.poker.fx_beginner_signin_day',
    'client_data.ui_scripts.poker.fx_button_icon_talent',
    'client_data.ui_scripts.poker.fx_head_default',
    'client_data.ui_scripts.poker.fx_head_middle',
    'client_data.ui_scripts.poker.fx_head_newyear',
    'client_data.ui_scripts.poker.fx_head_normal',
    'client_data.ui_scripts.poker.fx_newbie_entry',
    'client_data.ui_scripts.poker.fx_poker_3d_test',
    'client_data.ui_scripts.poker.fx_poker_battle_choose_bg',
    'client_data.ui_scripts.poker.fx_poker_battle_placer_shield',
    'client_data.ui_scripts.poker.fx_poker_battle_prepare_dealer_up_kp',
    'client_data.ui_scripts.poker.fx_poker_battle_ranking_player_allin',
    'client_data.ui_scripts.poker.fx_poker_battle_ranking_player_allin_loop',
    'client_data.ui_scripts.poker.fx_poker_battle_skill',
    'client_data.ui_scripts.poker.fx_poker_main_allin',
    'client_data.ui_scripts.poker.fx_poker_main_transition',
    'client_data.ui_scripts.poker.fx_poker_season_card_3d',
    'client_data.ui_scripts.poker.fx_poker_season_card_lv1',
    'client_data.ui_scripts.poker.fx_poker_season_card_lv2',
    'client_data.ui_scripts.poker.fx_poker_season_card_lv3',
    'client_data.ui_scripts.poker.fx_poker_season_card_lv4',
    'client_data.ui_scripts.poker.fx_poker_season_card_lv5',
    'client_data.ui_scripts.poker.fx_poker_season_card_lv6',
    'client_data.ui_scripts.poker.fx_poker_season_card_lv7',
    'client_data.ui_scripts.poker.fx_prepare_card_lock',
    'client_data.ui_scripts.poker.fx_present_ballon',
    'client_data.ui_scripts.poker.fx_present_cola',
    'client_data.ui_scripts.poker.fx_present_flower',
    'client_data.ui_scripts.poker.fx_season_end_cat',
    'client_data.ui_scripts.poker.fx_season_end_share_round',
    'client_data.ui_scripts.poker.fx_season_main_loop',
    'client_data.ui_scripts.poker.fx_skill_par',
    'client_data.ui_scripts.poker.gatepass_buy_level_pop',
    'client_data.ui_scripts.poker.gatepass_exchange',
    'client_data.ui_scripts.poker.gatepass_exchange_item',
    'client_data.ui_scripts.poker.gatepass_main',
    'client_data.ui_scripts.poker.gatepass_reward_pop',
    'client_data.ui_scripts.poker.gatepass_task_pop',
    'client_data.ui_scripts.poker.gatepass_unlock_pop',
    'client_data.ui_scripts.poker.home_chat',
    'client_data.ui_scripts.poker.home_friend_invite',
    'client_data.ui_scripts.poker.home_invite_pop',
    'client_data.ui_scripts.poker.home_online_pop',
    'client_data.ui_scripts.poker.home_playercard',
    'client_data.ui_scripts.poker.home_poker',
    'client_data.ui_scripts.poker.home_poker_friend',
    'client_data.ui_scripts.poker.home_poker_herochoose',
    'client_data.ui_scripts.poker.home_poker_temporarily',
    'client_data.ui_scripts.poker.home_time_pop',
    'client_data.ui_scripts.poker.lottery_cardpools',
    'client_data.ui_scripts.poker.lottery_cardpools_label',
    'client_data.ui_scripts.poker.lottery_cardpools_title_always',
    'client_data.ui_scripts.poker.lottery_cardpools_title_goods',
    'client_data.ui_scripts.poker.lottery_cardpools_title_temporary',
    'client_data.ui_scripts.poker.lottery_exchange',
    'client_data.ui_scripts.poker.lottery_player',
    'client_data.ui_scripts.poker.lottery_pop_detail',
    'client_data.ui_scripts.poker.lottery_settlement',
    'client_data.ui_scripts.poker.lottery_settlement_card',
    'client_data.ui_scripts.poker.main_guide',
    'client_data.ui_scripts.poker.main_guide_new',
    'client_data.ui_scripts.poker.main_matching_guide',
    'client_data.ui_scripts.poker.main_matching_guide_avg',
    'client_data.ui_scripts.poker.matching_select',
    'client_data.ui_scripts.poker.matching_select_tab_rocket',
    'client_data.ui_scripts.poker.matching_select_tap_normal',
    'client_data.ui_scripts.poker.matching_select_tap_rank',
    'client_data.ui_scripts.poker.matching_successful',
    'client_data.ui_scripts.poker.matching_successful_circle',
    'client_data.ui_scripts.poker.organization_appoint_pop',
    'client_data.ui_scripts.poker.organization_badge_pop',
    'client_data.ui_scripts.poker.organization_condition_pop',
    'client_data.ui_scripts.poker.organization_exit_pop',
    'client_data.ui_scripts.poker.organization_extension_pop',
    'client_data.ui_scripts.poker.organization_filtrate_pop',
    'client_data.ui_scripts.poker.organization_inform_pop',
    'client_data.ui_scripts.poker.organization_invitation_pop',
    'client_data.ui_scripts.poker.organization_location_pop',
    'client_data.ui_scripts.poker.organization_mail_pop',
    'client_data.ui_scripts.poker.organization_main',
    'client_data.ui_scripts.poker.organization_member_panel',
    'client_data.ui_scripts.poker.organization_message1',
    'client_data.ui_scripts.poker.organization_message2',
    'client_data.ui_scripts.poker.organization_message_detail_pop',
    'client_data.ui_scripts.poker.organization_message_panel',
    'client_data.ui_scripts.poker.organization_message_pop',
    'client_data.ui_scripts.poker.organization_qq_pop',
    'client_data.ui_scripts.poker.organization_ranking_panel',
    'client_data.ui_scripts.poker.organization_recruit',
    'client_data.ui_scripts.poker.organization_recruit_condition_pop',
    'client_data.ui_scripts.poker.organization_recruit_pop',
    'client_data.ui_scripts.poker.organization_request_pop',
    'client_data.ui_scripts.poker.organization_reward_pop',
    'client_data.ui_scripts.poker.organization_rule_pop',
    'client_data.ui_scripts.poker.organization_shop_panel',
    'client_data.ui_scripts.poker.organization_task_panel',
    'client_data.ui_scripts.poker.organization_tip',
    'client_data.ui_scripts.poker.play_tab',
    'client_data.ui_scripts.poker.player_biography_tips1',
    'client_data.ui_scripts.poker.player_hero_list',
    'client_data.ui_scripts.poker.player_hero_list_poker',
    'client_data.ui_scripts.poker.player_main',
    'client_data.ui_scripts.poker.player_message',
    'client_data.ui_scripts.poker.player_message1',
    'client_data.ui_scripts.poker.player_message2',
    'client_data.ui_scripts.poker.player_message3',
    'client_data.ui_scripts.poker.player_message_break_tips',
    'client_data.ui_scripts.poker.player_message_switch',
    'client_data.ui_scripts.poker.player_message_video',
    'client_data.ui_scripts.poker.player_pattern_break',
    'client_data.ui_scripts.poker.player_pattern_break2',
    'client_data.ui_scripts.poker.player_pattern_break_reward_list',
    'client_data.ui_scripts.poker.player_romm_switch',
    'client_data.ui_scripts.poker.player_romm_switch_pop',
    'client_data.ui_scripts.poker.player_upgrades_btn',
    'client_data.ui_scripts.poker.player_upgrades_reward',
    'client_data.ui_scripts.poker.player_upgrades_reward_list',
    'client_data.ui_scripts.poker.player_upgrades_reward_list_video',
    'client_data.ui_scripts.poker.player_upgrades_tips',
    'client_data.ui_scripts.poker.poker_achievement_card',
    'client_data.ui_scripts.poker.poker_achievement_pop',
    'client_data.ui_scripts.poker.poker_achievenment_card',
    'client_data.ui_scripts.poker.poker_activity_announce',
    'client_data.ui_scripts.poker.poker_activity_exchange',
    'client_data.ui_scripts.poker.poker_activity_item_exchange',
    'client_data.ui_scripts.poker.poker_activity_item_task',
    'client_data.ui_scripts.poker.poker_activity_main',
    'client_data.ui_scripts.poker.poker_activity_notice',
    'client_data.ui_scripts.poker.poker_activity_posters',
    'client_data.ui_scripts.poker.poker_activity_shift',
    'client_data.ui_scripts.poker.poker_activity_sole',
    'client_data.ui_scripts.poker.poker_activity_task',
    'client_data.ui_scripts.poker.poker_activity_task2',
    'client_data.ui_scripts.poker.poker_activity_task2_content1',
    'client_data.ui_scripts.poker.poker_activity_task2_content2',
    'client_data.ui_scripts.poker.poker_activity_title',
    'client_data.ui_scripts.poker.poker_battle_bet_pop',
    'client_data.ui_scripts.poker.poker_battle_blood',
    'client_data.ui_scripts.poker.poker_battle_btn',
    'client_data.ui_scripts.poker.poker_battle_card',
    'client_data.ui_scripts.poker.poker_battle_card_oblique',
    'client_data.ui_scripts.poker.poker_battle_chat',
    'client_data.ui_scripts.poker.poker_battle_choose',
    'client_data.ui_scripts.poker.poker_battle_choose_dealer',
    'client_data.ui_scripts.poker.poker_battle_continuous',
    'client_data.ui_scripts.poker.poker_battle_countdown',
    'client_data.ui_scripts.poker.poker_battle_croupier',
    'client_data.ui_scripts.poker.poker_battle_dealer_tap',
    'client_data.ui_scripts.poker.poker_battle_end',
    'client_data.ui_scripts.poker.poker_battle_end_list',
    'client_data.ui_scripts.poker.poker_battle_end_list_details',
    'client_data.ui_scripts.poker.poker_battle_end_list_infoem',
    'client_data.ui_scripts.poker.poker_battle_end_list_ranking',
    'client_data.ui_scripts.poker.poker_battle_end_list_role',
    'client_data.ui_scripts.poker.poker_battle_end_pop',
    'client_data.ui_scripts.poker.poker_battle_end_ranking_tips',
    'client_data.ui_scripts.poker.poker_battle_end_share',
    'client_data.ui_scripts.poker.poker_battle_end_tips1',
    'client_data.ui_scripts.poker.poker_battle_end_tips2',
    'client_data.ui_scripts.poker.poker_battle_event',
    'client_data.ui_scripts.poker.poker_battle_event_pop',
    'client_data.ui_scripts.poker.poker_battle_loading',
    'client_data.ui_scripts.poker.poker_battle_performance',
    'client_data.ui_scripts.poker.poker_battle_placer',
    'client_data.ui_scripts.poker.poker_battle_placer_0',
    'client_data.ui_scripts.poker.poker_battle_pop_formatiom',
    'client_data.ui_scripts.poker.poker_battle_prepare',
    'client_data.ui_scripts.poker.poker_battle_prepare_awaken',
    'client_data.ui_scripts.poker.poker_battle_prepare_buy',
    'client_data.ui_scripts.poker.poker_battle_prepare_dealer_up',
    'client_data.ui_scripts.poker.poker_battle_prepare_icon',
    'client_data.ui_scripts.poker.poker_battle_prepare_integral',
    'client_data.ui_scripts.poker.poker_battle_prepare_integral_change',
    'client_data.ui_scripts.poker.poker_battle_prepare_replace',
    'client_data.ui_scripts.poker.poker_battle_prepare_skills',
    'client_data.ui_scripts.poker.poker_battle_prepare_standings',
    'client_data.ui_scripts.poker.poker_battle_present',
    'client_data.ui_scripts.poker.poker_battle_pvp',
    'client_data.ui_scripts.poker.poker_battle_pvp_emoji',
    'client_data.ui_scripts.poker.poker_battle_pvp_players',
    'client_data.ui_scripts.poker.poker_battle_pvp_players_0',
    'client_data.ui_scripts.poker.poker_battle_pvp_players_text',
    'client_data.ui_scripts.poker.poker_battle_ranking',
    'client_data.ui_scripts.poker.poker_battle_ranking_chip',
    'client_data.ui_scripts.poker.poker_battle_ranking_player',
    'client_data.ui_scripts.poker.poker_battle_shop_tip',
    'client_data.ui_scripts.poker.poker_battle_start',
    'client_data.ui_scripts.poker.poker_battle_talent_pop',
    'client_data.ui_scripts.poker.poker_battle_tip_bond',
    'client_data.ui_scripts.poker.poker_battle_tip_card',
    'client_data.ui_scripts.poker.poker_battle_tip_card3',
    'client_data.ui_scripts.poker.poker_battle_tip_card5',
    'client_data.ui_scripts.poker.poker_battle_tip_coin',
    'client_data.ui_scripts.poker.poker_battle_tip_dealer',
    'client_data.ui_scripts.poker.poker_battle_tip_dealer3',
    'client_data.ui_scripts.poker.poker_battle_tip_player',
    'client_data.ui_scripts.poker.poker_battle_tip_talent',
    'client_data.ui_scripts.poker.poker_battle_title',
    'client_data.ui_scripts.poker.poker_card',
    'client_data.ui_scripts.poker.poker_card_settlement',
    'client_data.ui_scripts.poker.poker_codex_battle_card',
    'client_data.ui_scripts.poker.poker_codex_battle_dealer',
    'client_data.ui_scripts.poker.poker_codex_battle_develop',
    'client_data.ui_scripts.poker.poker_codex_battle_main',
    'client_data.ui_scripts.poker.poker_codex_battle_pattern',
    'client_data.ui_scripts.poker.poker_codex_battle_talent',
    'client_data.ui_scripts.poker.poker_codex_battle_wind',
    'client_data.ui_scripts.poker.poker_codex_card',
    'client_data.ui_scripts.poker.poker_codex_card_benediction',
    'client_data.ui_scripts.poker.poker_codex_card_details',
    'client_data.ui_scripts.poker.poker_codex_card_dice',
    'client_data.ui_scripts.poker.poker_codex_card_layer',
    'client_data.ui_scripts.poker.poker_codex_card_pop',
    'client_data.ui_scripts.poker.poker_codex_catcard',
    'client_data.ui_scripts.poker.poker_codex_catcard_details',
    'client_data.ui_scripts.poker.poker_codex_checkbox',
    'client_data.ui_scripts.poker.poker_codex_dealer_video',
    'client_data.ui_scripts.poker.poker_codex_fetter_details',
    'client_data.ui_scripts.poker.poker_codex_introduce_layer',
    'client_data.ui_scripts.poker.poker_codex_main',
    'client_data.ui_scripts.poker.poker_codex_prop_layer',
    'client_data.ui_scripts.poker.poker_codex_skill_pop',
    'client_data.ui_scripts.poker.poker_email',
    'client_data.ui_scripts.poker.poker_entry_team_input',
    'client_data.ui_scripts.poker.poker_entry_team_roomcode',
    'client_data.ui_scripts.poker.poker_friend_chat1',
    'client_data.ui_scripts.poker.poker_friend_chat2',
    'client_data.ui_scripts.poker.poker_friend_chat_pop_left',
    'client_data.ui_scripts.poker.poker_friend_chat_pop_right',
    'client_data.ui_scripts.poker.poker_friend_list_pop',
    'client_data.ui_scripts.poker.poker_friend_main',
    'client_data.ui_scripts.poker.poker_friend_main_add',
    'client_data.ui_scripts.poker.poker_friend_main_chat',
    'client_data.ui_scripts.poker.poker_login_agreement',
    'client_data.ui_scripts.poker.poker_login_get_pop',
    'client_data.ui_scripts.poker.poker_login_name',
    'client_data.ui_scripts.poker.poker_main',
    'client_data.ui_scripts.poker.poker_main_loading',
    'client_data.ui_scripts.poker.poker_main_matching_fail',
    'client_data.ui_scripts.poker.poker_main_personage',
    'client_data.ui_scripts.poker.poker_main_personage_head',
    'client_data.ui_scripts.poker.poker_main_personage_head_frame',
    'client_data.ui_scripts.poker.poker_main_personage_pop',
    'client_data.ui_scripts.poker.poker_main_pop',
    'client_data.ui_scripts.poker.poker_main_pop_inputbox',
    'client_data.ui_scripts.poker.poker_main_pop_lv',
    'client_data.ui_scripts.poker.poker_main_ranking',
    'client_data.ui_scripts.poker.poker_main_ranking_role_pop',
    'client_data.ui_scripts.poker.poker_main_room',
    'client_data.ui_scripts.poker.poker_main_room_avatar',
    'client_data.ui_scripts.poker.poker_main_room_firend_item',
    'client_data.ui_scripts.poker.poker_main_room_reward',
    'client_data.ui_scripts.poker.poker_main_room_role',
    'client_data.ui_scripts.poker.poker_main_room_selectrole',
    'client_data.ui_scripts.poker.poker_patch_notice',
    'client_data.ui_scripts.poker.poker_person_achieve',
    'client_data.ui_scripts.poker.poker_pop_watermark',
    'client_data.ui_scripts.poker.poker_poster_pop',
    'client_data.ui_scripts.poker.poker_prepare_catcard_shop',
    'client_data.ui_scripts.poker.poker_select_gamemode',
    'client_data.ui_scripts.poker.poker_select_gamemode_download1',
    'client_data.ui_scripts.poker.poker_select_gamemode_download2',
    'client_data.ui_scripts.poker.poker_select_gamemode_pop',
    'client_data.ui_scripts.poker.poker_set',
    'client_data.ui_scripts.poker.poker_set_basis',
    'client_data.ui_scripts.poker.poker_set_information',
    'client_data.ui_scripts.poker.poker_set_node_btn',
    'client_data.ui_scripts.poker.poker_set_node_checkbox',
    'client_data.ui_scripts.poker.poker_set_node_slider',
    'client_data.ui_scripts.poker.poker_set_node_switch',
    'client_data.ui_scripts.poker.poker_set_node_title',
    'client_data.ui_scripts.poker.poker_set_sound',
    'client_data.ui_scripts.poker.poker_tiaozi_new',
    'client_data.ui_scripts.poker.poker_tip_card3',
    'client_data.ui_scripts.poker.poker_wager_catcard_pop',
    'client_data.ui_scripts.poker.poker_wager_handcard',
    'client_data.ui_scripts.poker.poker_wager_main',
    'client_data.ui_scripts.poker.position_catcard',
    'client_data.ui_scripts.poker.position_recommend_battlecard',
    'client_data.ui_scripts.poker.position_recommend_benediction',
    'client_data.ui_scripts.poker.position_recommend_card',
    'client_data.ui_scripts.poker.position_recommend_card_tip',
    'client_data.ui_scripts.poker.position_recommend_catcard',
    'client_data.ui_scripts.poker.position_recommend_details',
    'client_data.ui_scripts.poker.position_recommend_formation',
    'client_data.ui_scripts.poker.position_recommend_hero',
    'client_data.ui_scripts.poker.position_recommend_input_pop',
    'client_data.ui_scripts.poker.position_recommend_intro',
    'client_data.ui_scripts.poker.position_recommend_intro_item',
    'client_data.ui_scripts.poker.position_recommend_main',
    'client_data.ui_scripts.poker.position_recommend_pop',
    'client_data.ui_scripts.poker.position_recommend_redact',
    'client_data.ui_scripts.poker.position_recommend_weapon',
    'client_data.ui_scripts.poker.prepare_battle_placer',
    'client_data.ui_scripts.poker.prepare_battlearray',
    'client_data.ui_scripts.poker.prepare_battlecard',
    'client_data.ui_scripts.poker.prepare_board_choose',
    'client_data.ui_scripts.poker.prepare_btn_chat',
    'client_data.ui_scripts.poker.prepare_card',
    'client_data.ui_scripts.poker.prepare_card_decks',
    'client_data.ui_scripts.poker.prepare_card_level1',
    'client_data.ui_scripts.poker.prepare_card_level2',
    'client_data.ui_scripts.poker.prepare_card_level3',
    'client_data.ui_scripts.poker.prepare_card_level4',
    'client_data.ui_scripts.poker.prepare_card_pattern',
    'client_data.ui_scripts.poker.prepare_card_pattern_pop',
    'client_data.ui_scripts.poker.prepare_catcard',
    'client_data.ui_scripts.poker.prepare_catcard_min',
    'client_data.ui_scripts.poker.prepare_catcard_shop',
    'client_data.ui_scripts.poker.prepare_catcard_tip',
    'client_data.ui_scripts.poker.prepare_catcard_tip2',
    'client_data.ui_scripts.poker.prepare_catcard_tipcard',
    'client_data.ui_scripts.poker.prepare_choice_equip_pop',
    'client_data.ui_scripts.poker.prepare_countdown',
    'client_data.ui_scripts.poker.prepare_fetter_item',
    'client_data.ui_scripts.poker.prepare_fetter_tip',
    'client_data.ui_scripts.poker.prepare_give_card',
    'client_data.ui_scripts.poker.prepare_handcard',
    'client_data.ui_scripts.poker.prepare_main',
    'client_data.ui_scripts.poker.prepare_prop_choose',
    'client_data.ui_scripts.poker.prepare_result_money',
    'client_data.ui_scripts.poker.prepare_right_btn',
    'client_data.ui_scripts.poker.prepare_right_opponent_btn',
    'client_data.ui_scripts.poker.prepare_score',
    'client_data.ui_scripts.poker.prepare_score_board_item',
    'client_data.ui_scripts.poker.prepare_select_card',
    'client_data.ui_scripts.poker.prepare_simple_catcard',
    'client_data.ui_scripts.poker.prepare_simple_tip',
    'client_data.ui_scripts.poker.prepare_skill',
    'client_data.ui_scripts.poker.prepare_skill_item',
    'client_data.ui_scripts.poker.prepare_skill_item2',
    'client_data.ui_scripts.poker.prepare_skill_tip',
    'client_data.ui_scripts.poker.prepare_skip_word',
    'client_data.ui_scripts.poker.prepare_treasure',
    'client_data.ui_scripts.poker.room_invitation_pop',
    'client_data.ui_scripts.poker.season_end',
    'client_data.ui_scripts.poker.season_end_share',
    'client_data.ui_scripts.poker.season_main',
    'client_data.ui_scripts.poker.season_review',
    'client_data.ui_scripts.poker.season_reward_activation',
    'client_data.ui_scripts.poker.season_reward_activation_schedule',
    'client_data.ui_scripts.poker.season_reward_dan',
    'client_data.ui_scripts.poker.season_reward_dan_schedule',
    'client_data.ui_scripts.poker.season_share',
    'client_data.ui_scripts.poker.season_share_achievement',
    'client_data.ui_scripts.poker.season_share_pop',
    'client_data.ui_scripts.poker.season_share_rank',
    'client_data.ui_scripts.poker.season_share_ranking',
    'client_data.ui_scripts.poker.share_pop',
    'client_data.ui_scripts.poker.store_arena_preview',
    'client_data.ui_scripts.poker.store_fight',
    'client_data.ui_scripts.poker.store_main',
    'client_data.ui_scripts.poker.store_player',
    'client_data.ui_scripts.poker.store_player_preview',
    'client_data.ui_scripts.poker.store_pop_buy',
    'client_data.ui_scripts.poker.store_pop_buy_bag',
    'client_data.ui_scripts.poker.store_poster_panel_item',
    'client_data.ui_scripts.poker.store_property',
    'client_data.ui_scripts.poker.store_recommend',
    'client_data.ui_scripts.v2.common_color',
    'client_data.ui_scripts.v2.common_goods',
    'client_data.ui_scripts.v3.acti_6th_cause',
    'client_data.ui_scripts.v3.acti_6th_challenge',
    'client_data.ui_scripts.v3.acti_6th_challenge_monster',
    'client_data.ui_scripts.v3.acti_6th_common_reward',
    'client_data.ui_scripts.v3.acti_6th_defend_entry',
    'client_data.ui_scripts.v3.acti_6th_enterschool',
    'client_data.ui_scripts.v3.acti_6th_lottery_exchange_confirm',
    'client_data.ui_scripts.v3.acti_6th_lottery_pop_mission',
    'client_data.ui_scripts.v3.acti_6th_lottery_pop_shop',
    'client_data.ui_scripts.v3.acti_6th_lottery_pop_task',
    'client_data.ui_scripts.v3.acti_6th_main',
    'client_data.ui_scripts.v3.acti_6th_map_game_result_success',
    'client_data.ui_scripts.v3.acti_6th_monster_challenge',
    'client_data.ui_scripts.v3.acti_6th_pop_confirm',
    'client_data.ui_scripts.v3.acti_6th_portrait',
    'client_data.ui_scripts.v3.acti_6th_pve_answer',
    'client_data.ui_scripts.v3.acti_6th_pve_attack',
    'client_data.ui_scripts.v3.acti_6th_pve_main',
    'client_data.ui_scripts.v3.acti_6th_pve_select',
    'client_data.ui_scripts.v3.acti_6th_question',
    'client_data.ui_scripts.v3.acti_6th_question_entry',
    'client_data.ui_scripts.v3.acti_6th_question_result',
    'client_data.ui_scripts.v3.acti_6th_question_result_panel',
    'client_data.ui_scripts.v3.acti_6th_rank',
    'client_data.ui_scripts.v3.acti_6th_registrar',
    'client_data.ui_scripts.v3.acti_6th_rules',
    'client_data.ui_scripts.v3.acti_6th_text',
    'client_data.ui_scripts.v3.acti_comeback_fund',
    'client_data.ui_scripts.v3.acti_heluhelu_entry',
    'client_data.ui_scripts.v3.acti_huanshu2_common_pop',
    'client_data.ui_scripts.v3.acti_huanshu2_pop_batches',
    'client_data.ui_scripts.v3.acti_huanshu2_tip',
    'client_data.ui_scripts.v3.acti_huanshu_avg',
    'client_data.ui_scripts.v3.acti_huanshu_avg_auto',
    'client_data.ui_scripts.v3.acti_huanshu_avg_choice',
    'client_data.ui_scripts.v3.acti_huanshu_avg_dialog',
    'client_data.ui_scripts.v3.acti_huanshu_avg_next',
    'client_data.ui_scripts.v3.acti_huanshu_avg_review',
    'client_data.ui_scripts.v3.acti_huanshu_avg_skip',
    'client_data.ui_scripts.v3.acti_huanshu_avg_speed',
    'client_data.ui_scripts.v3.acti_maid_battlepass',
    'client_data.ui_scripts.v3.acti_season_main',
    'client_data.ui_scripts.v3.acti_season_shop_pop',
    'client_data.ui_scripts.v3.acti_springfest2022_missions',
    'client_data.ui_scripts.v3.acti_springfest2022_shop',
    'client_data.ui_scripts.v3.acti_wish_office',
    'client_data.ui_scripts.v3.acti_yiliya_gain_pop',
    'client_data.ui_scripts.v3.acti_yiliya_reward',
    'client_data.ui_scripts.v3.acti_yingning_buy_pop',
    'client_data.ui_scripts.v3.acti_yingning_exchange_confirm',
    'client_data.ui_scripts.v3.acti_yingning_exchange_pop',
    'client_data.ui_scripts.v3.acti_yingning_main',
    'client_data.ui_scripts.v3.acti_yingning_mission_pop',
    'client_data.ui_scripts.v3.acti_yingning_rules',
    'client_data.ui_scripts.v3.acti_yingning_shop',
    'client_data.ui_scripts.v3.acti_yingning_tip',
    'client_data.ui_scripts.v3.acti_yingning_tips_pop',
    'client_data.ui_scripts.v3.acti_zhuque_mission_pop',
    'client_data.ui_scripts.v3.acti_zhuque_rules',
    'client_data.ui_scripts.v3.acti_zhuque_shop_pop',
    'client_data.ui_scripts.v3.battlepass_grade_full',
    'client_data.ui_scripts.v3.battlepass_grade_main',
    'client_data.ui_scripts.v3.battlepass_newstart2',
    'client_data.ui_scripts.v3.battlepass_purchase',
    'client_data.ui_scripts.v3.battlepass_purchase_content',
    'client_data.ui_scripts.v3.battlepass_shop_confirm',
    'client_data.ui_scripts.v3.common_heroselect_pop',
    'client_data.ui_scripts.v3.common_pop_confirm',
    'client_data.ui_scripts.v3.entry_qualifier_bp',
    'client_data.ui_scripts.v3.entry_qualifier_bp_blue',
    'client_data.ui_scripts.v3.entry_team_shared_pop',
    'client_data.ui_scripts.v3.fx_head_catpaw',
    'client_data.ui_scripts.v3.login',
    'client_data.ui_scripts.v3.menu_prepare_equip',
    'client_data.ui_scripts.v3.menu_prepare_equip_list',
    'client_data.ui_scripts.v3.menu_prepare_equip_plan',
    'client_data.ui_scripts.v3.menu_prepare_main',
    'client_data.ui_scripts.v3.menu_prepare_support_set',
    'client_data.ui_scripts.v3.menu_prepare_support_set_pop',
    'client_data.ui_scripts.v3.result_qualifier_star_legend',
    'client_data.ui_scripts.v3.select_main',
    'client_data.ui_scripts.v3.select_main_skin',
    'client_data.ui_scripts.v3.select_share_turntable',
    'client_data.ui_scripts.v3.select_shared_turntable',
    'client_data.ui_scripts.v3.select_skin_choose',
    'client_data.ui_scripts.v3.setting_content_vip',
    'client_data.ui_scripts.v3.share_pop',
    'client_data.ui_scripts.v3.submenu_title_pop_review_yingning',
    'client_data.ui_scripts.v3.vip_share_hero',
    'client_data.ui_scripts.v3.vip_share_hero_list',
    'client_data.ui_text_data',
    'client_data.ui_version_data',
    'client_data.unique_kill_data',
    'client_data.unique_relationship_data',
    'client_data.vip_lvup_tip_data',
    'client_data.yuanbao_show_data',
    'common_data.CameraConf',
    'common_data.ConstProp',
    'common_data.EditorSceneData',
    'common_data.GameControllerData',
    'common_data.GameWorldData',
    'common_data.HeroListHelperMethod',
    'common_data.HeroListHelper_h52',
    'common_data.HeroListHelper_h52ea',
    'common_data.HeroListHelper_h52hmt',
    'common_data.HeroListHelper_h52naxx2gb',
    'common_data.MsgConst',
    'common_data.a_stick_effect_on_hero_data',
    'common_data.achievement_common_data',
    'common_data.achievement_condi_concern_data',
    'common_data.achievement_data',
    'common_data.achievement_dye_score_data',
    'common_data.achievement_fashion_theme_data',
    'common_data.achievement_hero_data',
    'common_data.achievement_hero_fashion_score_data',
    'common_data.achievement_hero_score_data',
    'common_data.achievement_level_data',
    'common_data.achievement_level_data_h52',
    'common_data.achievement_level_data_h52ea',
    'common_data.achievement_rank_season_time_data',
    'common_data.achievement_title_data',
    'common_data.acti_2022_quiz_data',
    'common_data.acti_2022_team_msg_data',
    'common_data.acti_2022_teamwork_data',
    'common_data.acti_2022_twin_clues_data',
    'common_data.acti_2022_twin_data',
    'common_data.acti_2022_twin_line_data',
    'common_data.acti_2022_twin_misc_data',
    'common_data.acti_2022_twin_tower_progress_data',
    'common_data.acti_2022_wanhuayixin_data',
    'common_data.acti_2022_wanhuayixin_progress_data',
    'common_data.acti_42_data',
    'common_data.acti_anniv_2023_hero_reward_data',
    'common_data.acti_anniv_2023_interview_reward_data',
    'common_data.acti_anniv_2023_item_lottery_data',
    'common_data.acti_anniv_2023_map_data',
    'common_data.acti_anniv_2023_node_data',
    'common_data.acti_anniv_2023_overall_reward_data',
    'common_data.acti_anniv_2023_rand_reward_data',
    'common_data.acti_anniv_2023_words_lottery_data',
    'common_data.acti_anniv_2024_boss_reward_data',
    'common_data.acti_anniv_2024_config_data',
    'common_data.acti_anniv_2024_enemy_data',
    'common_data.acti_anniv_2024_enemy_question_data',
    'common_data.acti_anniv_2024_hero_data',
    'common_data.acti_anniv_2024_school_data',
    'common_data.acti_antoneva_bp_level_data',
    'common_data.acti_antoneva_bp_pack_data',
    'common_data.acti_antuoniewa_node_data',
    'common_data.acti_antuoniewa_task_data',
    'common_data.acti_avg_comic_data',
    'common_data.acti_avg_info_data',
    'common_data.acti_avg_info_data_2023',
    'common_data.acti_avg_trigger_data',
    'common_data.acti_avg_video_path_data',
    'common_data.acti_cutebattle_monitor_data',
    'common_data.acti_cutebattle_question_data',
    'common_data.acti_cutebattle_question_level_data',
    'common_data.acti_cutebattlebp_data',
    'common_data.acti_eii_avg_data',
    'common_data.acti_eii_chat_list_data',
    'common_data.acti_eii_consts_data',
    'common_data.acti_eii_goto_data',
    'common_data.acti_eii_public_chat_data',
    'common_data.acti_eii_sign_reward_data',
    'common_data.acti_eii_task_data',
    'common_data.acti_eii_time_data',
    'common_data.acti_intro_data',
    'common_data.acti_kaitian_avg_data',
    'common_data.acti_kaitian_score_reward_one_data',
    'common_data.acti_kaitian_score_reward_two_data',
    'common_data.acti_kaitian_story_data',
    'common_data.acti_longnvbp_data',
    'common_data.acti_map01_data',
    'common_data.acti_map01_trigger_data',
    'common_data.acti_nation_day_2021_chat_custom_data',
    'common_data.acti_nation_day_2021_chat_detail_data',
    'common_data.acti_nation_day_2021_chat_hero_data',
    'common_data.acti_nation_day_2021_signin_data',
    'common_data.acti_nation_day_2021_travel_ranking_data',
    'common_data.acti_newyear2021_ju_process_data',
    'common_data.acti_qingming_avg_data',
    'common_data.acti_qingming_lottery_data',
    'common_data.acti_qingming_lottery_probability_data',
    'common_data.acti_qingming_medal_data',
    'common_data.acti_qingming_params_data',
    'common_data.acti_qingming_teahouse_data',
    'common_data.acti_qingming_teahouse_data_h52',
    'common_data.acti_qingming_teahouse_data_h52naxx2gb',
    'common_data.acti_qingming_teahouse_item_data',
    'common_data.acti_re0_dye_info_data',
    'common_data.acti_re0_lottery_data',
    'common_data.acti_return_cards_data',
    'common_data.acti_return_pop_avg_data',
    'common_data.acti_spring_festival_2022_avg_data',
    'common_data.acti_spring_festival_2022_daily_task_data',
    'common_data.acti_spring_festival_2022_weekly_task_data',
    'common_data.acti_travel_avg_data',
    'common_data.acti_travel_postcard_data',
    'common_data.acti_travel_time_data',
    'common_data.acti_valentine_data',
    'common_data.acti_world_share_process_data',
    'common_data.acti_world_share_reward_data',
    'common_data.acti_world_share_shop_data',
    'common_data.acti_world_share_text_data',
    'common_data.acti_xsqy_avg_data',
    'common_data.acti_xsqy_bless_cond_data',
    'common_data.acti_xsqy_const_data',
    'common_data.acti_xsqy_free_chance_data',
    'common_data.acti_xsqy_mei_level_data',
    'common_data.acti_xsqy_prob_data',
    'common_data.acti_xsqy_rewards_data',
    'common_data.acti_xsqy_subacti_time_data',
    'common_data.acti_xsqy_title_data',
    'common_data.acti_yiguibp_data',
    'common_data.action_data',
    'common_data.activity_2021_data',
    'common_data.activity_avg_doc_data',
    'common_data.activity_common_avg_branch_data',
    'common_data.activity_common_avg_data',
    'common_data.activity_daily_signin_data',
    'common_data.activity_daily_signin_data_h52',
    'common_data.activity_daily_signin_data_h52naxx2gb',
    'common_data.activity_daily_signin_poster_data',
    'common_data.activity_daily_signin_poster_data_h52',
    'common_data.activity_daily_signin_poster_data_h52ea',
    'common_data.activity_daily_signin_poster_data_h52hmt',
    'common_data.activity_daily_signin_poster_data_h52naxx2gb',
    'common_data.activity_digging_reward_data',
    'common_data.activity_exchange_by_id_data',
    'common_data.activity_exchange_data',
    'common_data.activity_exchange_probability_data',
    'common_data.activity_konosuba_city_data',
    'common_data.activity_konosuba_gold_icon_data',
    'common_data.activity_konosuba_param_data',
    'common_data.activity_konosuba_preview_reward_data',
    'common_data.activity_konosuba_probability_data',
    'common_data.activity_mail_data',
    'common_data.activity_poster_base_data',
    'common_data.activity_poster_data',
    'common_data.activity_rank_data',
    'common_data.activity_recall_banner_data',
    'common_data.activity_recall_config_data',
    'common_data.activity_recall_exchange_data',
    'common_data.activity_recall_foundation_data',
    'common_data.activity_recall_invite_data',
    'common_data.activity_sign_data',
    'common_data.activity_special_reward_operate_data',
    'common_data.activity_tab_base_data',
    'common_data.activity_tab_data',
    'common_data.activity_tab_origin_picture_data',
    'common_data.activity_task_data',
    'common_data.activity_task_generate_data',
    'common_data.activity_time_limited_base_data',
    'common_data.activity_time_limited_data',
    'common_data.activity_week_loop_data',
    'common_data.activity_yandi_armor_data',
    'common_data.activity_yandi_armor_reward_data',
    'common_data.ad_card_data',
    'common_data.ad_quality_2_data',
    'common_data.ad_quality_data',
    'common_data.ad_quality_template_data',
    'common_data.ad_reroll_data',
    'common_data.address_collection_item_data',
    'common_data.adv_ab_test_data',
    'common_data.adv_ab_test_sampling_data',
    'common_data.adv_reward_data',
    'common_data.advanced_course_data',
    'common_data.ai_area_demond_weight_data',
    'common_data.ai_area_pos_data',
    'common_data.ai_area_route_data',
    'common_data.ai_attack_dragon_param_data',
    'common_data.ai_attribute_adjustment_common_data',
    'common_data.ai_attribute_adjustment_data',
    'common_data.ai_basic_param_data',
    'common_data.ai_basic_task_priority_data',
    'common_data.ai_battle_focus_data',
    'common_data.ai_battle_mode_equip_recommend_data',
    'common_data.ai_calc_defend_base_score_data',
    'common_data.ai_calc_hero_equip_power_data',
    'common_data.ai_calc_hero_gold_power_data',
    'common_data.ai_calc_hero_hp_power_data',
    'common_data.ai_calc_hero_immediate_power_data',
    'common_data.ai_calc_hero_level_power_data',
    'common_data.ai_chat_data',
    'common_data.ai_choose_hero_data',
    'common_data.ai_cluster_data',
    'common_data.ai_color_to_area_data',
    'common_data.ai_combo_data',
    'common_data.ai_command_tree_data',
    'common_data.ai_debug_data',
    'common_data.ai_encounter_fire_target_formula_data',
    'common_data.ai_encounter_score_data',
    'common_data.ai_encounter_score_formula_data',
    'common_data.ai_enemy_power_data',
    'common_data.ai_equipment_recommend_data',
    'common_data.ai_execute_vote_data',
    'common_data.ai_fight_busy_level_data',
    'common_data.ai_fire_target_dis_param_data',
    'common_data.ai_fire_target_hp_param_data',
    'common_data.ai_forbid_dress_data',
    'common_data.ai_grass_point_data',
    'common_data.ai_hero_ability_data',
    'common_data.ai_hero_awake_levelup_data',
    'common_data.ai_hero_levelup_data',
    'common_data.ai_hero_levelup_data2',
    'common_data.ai_hero_like_data',
    'common_data.ai_hero_summon_command_tree_data',
    'common_data.ai_initiate_vote_data',
    'common_data.ai_macro_tree_data',
    'common_data.ai_name_data',
    'common_data.ai_name_data_h52',
    'common_data.ai_name_data_h52ea',
    'common_data.ai_name_data_h52hmt',
    'common_data.ai_name_data_h52naxx2gb',
    'common_data.ai_neighbor_area_data',
    'common_data.ai_pos_area_data',
    'common_data.ai_reserved_tag_data',
    'common_data.ai_road_to_command_data',
    'common_data.ai_road_to_command_pos_data',
    'common_data.ai_route_point_data',
    'common_data.ai_rune_default_plan_data',
    'common_data.ai_score_tree_data',
    'common_data.ai_scuffle_equip_recommend_data',
    'common_data.ai_skill_data',
    'common_data.ai_specify_attribute_adjustment_data',
    'common_data.ai_sunshine_tree.1709301',
    'common_data.ai_sunshine_tree.1709503',
    'common_data.ai_sunshine_tree.1709726',
    'common_data.ai_sunshine_tree.1712477',
    'common_data.ai_sunshine_tree.1713924',
    'common_data.ai_sunshine_tree.1714242',
    'common_data.ai_sunshine_tree.1714311',
    'common_data.ai_sunshine_tree.1714330',
    'common_data.ai_sunshine_tree.1714340',
    'common_data.ai_sunshine_tree.1714387',
    'common_data.ai_sunshine_tree.1714397',
    'common_data.ai_sunshine_tree.1714882',
    'common_data.ai_sunshine_tree.1715387',
    'common_data.ai_sunshine_tree.1716258',
    'common_data.ai_sunshine_tree.1716522',
    'common_data.ai_sunshine_tree.1716653',
    'common_data.ai_sunshine_tree.1716672',
    'common_data.ai_sunshine_tree.1716777',
    'common_data.ai_sunshine_tree.1716928',
    'common_data.ai_sunshine_tree.1717012',
    'common_data.ai_sunshine_tree.1717173',
    'common_data.ai_sunshine_tree.1717383',
    'common_data.ai_sunshine_tree.1717408',
    'common_data.ai_sunshine_tree.1717587',
    'common_data.ai_sunshine_tree.1717687',
    'common_data.ai_sunshine_tree.1717765',
    'common_data.ai_sunshine_tree.1718137',
    'common_data.ai_sunshine_tree.1718221',
    'common_data.ai_sunshine_tree.1718288',
    'common_data.ai_sunshine_tree.1832140',
    'common_data.ai_sunshine_tree.202560',
    'common_data.ai_sunshine_tree.503068',
    'common_data.ai_sunshine_tree.FsTest',
    'common_data.ai_sunshine_tree.card_player_ai',
    'common_data.ai_sunshine_tree.fear_ai',
    'common_data.ai_sunshine_tree.monster_random_move',
    'common_data.ai_sunshine_tree_debug.1709301',
    'common_data.ai_sunshine_tree_debug.1709503',
    'common_data.ai_sunshine_tree_debug.1709726',
    'common_data.ai_sunshine_tree_debug.1712477',
    'common_data.ai_sunshine_tree_debug.1713924',
    'common_data.ai_sunshine_tree_debug.1714242',
    'common_data.ai_sunshine_tree_debug.1714311',
    'common_data.ai_sunshine_tree_debug.1714330',
    'common_data.ai_sunshine_tree_debug.1714340',
    'common_data.ai_sunshine_tree_debug.1714387',
    'common_data.ai_sunshine_tree_debug.1714397',
    'common_data.ai_sunshine_tree_debug.1714882',
    'common_data.ai_sunshine_tree_debug.1715387',
    'common_data.ai_sunshine_tree_debug.1716258',
    'common_data.ai_sunshine_tree_debug.1716522',
    'common_data.ai_sunshine_tree_debug.1716653',
    'common_data.ai_sunshine_tree_debug.1716672',
    'common_data.ai_sunshine_tree_debug.1716777',
    'common_data.ai_sunshine_tree_debug.1716928',
    'common_data.ai_sunshine_tree_debug.1717012',
    'common_data.ai_sunshine_tree_debug.1717173',
    'common_data.ai_sunshine_tree_debug.1717383',
    'common_data.ai_sunshine_tree_debug.1717408',
    'common_data.ai_sunshine_tree_debug.1717587',
    'common_data.ai_sunshine_tree_debug.1717687',
    'common_data.ai_sunshine_tree_debug.1717765',
    'common_data.ai_sunshine_tree_debug.1718137',
    'common_data.ai_sunshine_tree_debug.1718221',
    'common_data.ai_sunshine_tree_debug.1718288',
    'common_data.ai_sunshine_tree_debug.1832140',
    'common_data.ai_sunshine_tree_debug.202560',
    'common_data.ai_sunshine_tree_debug.503068',
    'common_data.ai_sunshine_tree_debug.FsTest',
    'common_data.ai_sunshine_tree_debug.card_player_ai',
    'common_data.ai_sunshine_tree_debug.fear_ai',
    'common_data.ai_sunshine_tree_debug.monster_random_move',
    'common_data.ai_target_role_param_data',
    'common_data.ai_task_busy_level_data',
    'common_data.ai_task_tree_data',
    'common_data.ai_tick_serial_data',
    'common_data.ai_train_tree_data',
    'common_data.ai_tree.ai_import_relation',
    'common_data.ai_tree.all_node_name_map',
    'common_data.ai_tree.bt100001',
    'common_data.ai_tree.bt100042',
    'common_data.ai_tree.bt100255',
    'common_data.ai_tree.bt100283',
    'common_data.ai_tree.bt100322',
    'common_data.ai_tree.bt100515',
    'common_data.ai_tree.bt101511',
    'common_data.ai_tree.bt101513',
    'common_data.ai_tree.bt101515',
    'common_data.ai_tree.bt101519',
    'common_data.ai_tree.bt101738',
    'common_data.ai_tree.bt101794',
    'common_data.ai_tree.bt1700001',
    'common_data.ai_tree.bt1700091',
    'common_data.ai_tree.bt1700168',
    'common_data.ai_tree.bt1700261',
    'common_data.ai_tree.bt1700312',
    'common_data.ai_tree.bt1700780',
    'common_data.ai_tree.bt1700832',
    'common_data.ai_tree.bt1701565',
    'common_data.ai_tree.bt1701593',
    'common_data.ai_tree.bt1701802',
    'common_data.ai_tree.bt1702494',
    'common_data.ai_tree.bt1702555',
    'common_data.ai_tree.bt1702579',
    'common_data.ai_tree.bt1703153',
    'common_data.ai_tree.bt1703213',
    'common_data.ai_tree.bt1703368',
    'common_data.ai_tree.bt1703431',
    'common_data.ai_tree.bt1703612',
    'common_data.ai_tree.bt1703665',
    'common_data.ai_tree.bt1703681',
    'common_data.ai_tree.bt1703822',
    'common_data.ai_tree.bt1703945',
    'common_data.ai_tree.bt1704121',
    'common_data.ai_tree.bt1704346',
    'common_data.ai_tree.bt1704350',
    'common_data.ai_tree.bt1704379',
    'common_data.ai_tree.bt1704431',
    'common_data.ai_tree.bt1704595',
    'common_data.ai_tree.bt1704709',
    'common_data.ai_tree.bt1706132',
    'common_data.ai_tree.bt1706281',
    'common_data.ai_tree.bt1706282',
    'common_data.ai_tree.bt1706283',
    'common_data.ai_tree.bt1706284',
    'common_data.ai_tree.bt1706285',
    'common_data.ai_tree.bt1706286',
    'common_data.ai_tree.bt1706289',
    'common_data.ai_tree.bt1706432',
    'common_data.ai_tree.bt1706433',
    'common_data.ai_tree.bt1706631',
    'common_data.ai_tree.bt1706702',
    'common_data.ai_tree.bt1706929',
    'common_data.ai_tree.bt1706958',
    'common_data.ai_tree.bt1707031',
    'common_data.ai_tree.bt1707743',
    'common_data.ai_tree.bt1707799',
    'common_data.ai_tree.bt1707907',
    'common_data.ai_tree.bt1708031',
    'common_data.ai_tree.bt1708195',
    'common_data.ai_tree.bt1708247',
    'common_data.ai_tree.bt1708358',
    'common_data.ai_tree.bt1708509',
    'common_data.ai_tree.bt1708708',
    'common_data.ai_tree.bt1708845',
    'common_data.ai_tree.bt1709043',
    'common_data.ai_tree.bt1709130',
    'common_data.ai_tree.bt1709301',
    'common_data.ai_tree.bt1709384',
    'common_data.ai_tree.bt1709503',
    'common_data.ai_tree.bt1709586',
    'common_data.ai_tree.bt1709665',
    'common_data.ai_tree.bt1709726',
    'common_data.ai_tree.bt1709787',
    'common_data.ai_tree.bt1709932',
    'common_data.ai_tree.bt1709937',
    'common_data.ai_tree.bt1709938',
    'common_data.ai_tree.bt1709989',
    'common_data.ai_tree.bt1710011',
    'common_data.ai_tree.bt1710012',
    'common_data.ai_tree.bt1710070',
    'common_data.ai_tree.bt1710274',
    'common_data.ai_tree.bt1710292',
    'common_data.ai_tree.bt1710710',
    'common_data.ai_tree.bt1710711',
    'common_data.ai_tree.bt1710712',
    'common_data.ai_tree.bt1710713',
    'common_data.ai_tree.bt1710714',
    'common_data.ai_tree.bt1710715',
    'common_data.ai_tree.bt1710716',
    'common_data.ai_tree.bt1710798',
    'common_data.ai_tree.bt1710932',
    'common_data.ai_tree.bt1711135',
    'common_data.ai_tree.bt1711223',
    'common_data.ai_tree.bt1711224',
    'common_data.ai_tree.bt1711227',
    'common_data.ai_tree.bt1711228',
    'common_data.ai_tree.bt1711241',
    'common_data.ai_tree.bt1711242',
    'common_data.ai_tree.bt1711243',
    'common_data.ai_tree.bt1711244',
    'common_data.ai_tree.bt1711446',
    'common_data.ai_tree.bt1711833',
    'common_data.ai_tree.bt1711946',
    'common_data.ai_tree.bt1711976',
    'common_data.ai_tree.bt1712166',
    'common_data.ai_tree.bt1712477',
    'common_data.ai_tree.bt1712526',
    'common_data.ai_tree.bt1712643',
    'common_data.ai_tree.bt1712678',
    'common_data.ai_tree.bt1713432',
    'common_data.ai_tree.bt1713513',
    'common_data.ai_tree.bt1713581',
    'common_data.ai_tree.bt1713596',
    'common_data.ai_tree.bt1713687',
    'common_data.ai_tree.bt1713710',
    'common_data.ai_tree.bt1713715',
    'common_data.ai_tree.bt1713739',
    'common_data.ai_tree.bt1713924',
    'common_data.ai_tree.bt1714242',
    'common_data.ai_tree.bt1714311',
    'common_data.ai_tree.bt1714330',
    'common_data.ai_tree.bt1714340',
    'common_data.ai_tree.bt1714368',
    'common_data.ai_tree.bt1714387',
    'common_data.ai_tree.bt1714397',
    'common_data.ai_tree.bt1714416',
    'common_data.ai_tree.bt1714426',
    'common_data.ai_tree.bt1714882',
    'common_data.ai_tree.bt1714959',
    'common_data.ai_tree.bt1715387',
    'common_data.ai_tree.bt1716138',
    'common_data.ai_tree.bt1716258',
    'common_data.ai_tree.bt1716483',
    'common_data.ai_tree.bt1716522',
    'common_data.ai_tree.bt1716634',
    'common_data.ai_tree.bt1716653',
    'common_data.ai_tree.bt1716672',
    'common_data.ai_tree.bt1716777',
    'common_data.ai_tree.bt1716928',
    'common_data.ai_tree.bt1717012',
    'common_data.ai_tree.bt1717173',
    'common_data.ai_tree.bt1717347',
    'common_data.ai_tree.bt1717383',
    'common_data.ai_tree.bt1717408',
    'common_data.ai_tree.bt1717523',
    'common_data.ai_tree.bt1717587',
    'common_data.ai_tree.bt1717662',
    'common_data.ai_tree.bt1717687',
    'common_data.ai_tree.bt1717765',
    'common_data.ai_tree.bt1718137',
    'common_data.ai_tree.bt1718221',
    'common_data.ai_tree.bt1718288',
    'common_data.ai_tree.bt1718477',
    'common_data.ai_tree.bt1718478',
    'common_data.ai_tree.bt1718479',
    'common_data.ai_tree.bt1718480',
    'common_data.ai_tree.bt1718481',
    'common_data.ai_tree.bt1718482',
    'common_data.ai_tree.bt1718503',
    'common_data.ai_tree.bt1718558',
    'common_data.ai_tree.bt1718559',
    'common_data.ai_tree.bt1718560',
    'common_data.ai_tree.bt1718561',
    'common_data.ai_tree.bt1718562',
    'common_data.ai_tree.bt1718563',
    'common_data.ai_tree.bt1718564',
    'common_data.ai_tree.bt1718754',
    'common_data.ai_tree.bt1718755',
    'common_data.ai_tree.bt1718756',
    'common_data.ai_tree.bt1718757',
    'common_data.ai_tree.bt1718758',
    'common_data.ai_tree.bt1718759',
    'common_data.ai_tree.bt1718760',
    'common_data.ai_tree.bt1718889',
    'common_data.ai_tree.bt1718890',
    'common_data.ai_tree.bt1718891',
    'common_data.ai_tree.bt1718892',
    'common_data.ai_tree.bt1718893',
    'common_data.ai_tree.bt1718894',
    'common_data.ai_tree.bt1718895',
    'common_data.ai_tree.bt1719010',
    'common_data.ai_tree.bt1719011',
    'common_data.ai_tree.bt1719012',
    'common_data.ai_tree.bt1719013',
    'common_data.ai_tree.bt1719014',
    'common_data.ai_tree.bt1719015',
    'common_data.ai_tree.bt1719020',
    'common_data.ai_tree.bt1719146',
    'common_data.ai_tree.bt1719147',
    'common_data.ai_tree.bt1719148',
    'common_data.ai_tree.bt1719149',
    'common_data.ai_tree.bt1719150',
    'common_data.ai_tree.bt1719151',
    'common_data.ai_tree.bt1719152',
    'common_data.ai_tree.bt1800146',
    'common_data.ai_tree.bt1800453',
    'common_data.ai_tree.bt1800494',
    'common_data.ai_tree.bt1800770',
    'common_data.ai_tree.bt1801384',
    'common_data.ai_tree.bt1801443',
    'common_data.ai_tree.bt1801529',
    'common_data.ai_tree.bt1801651',
    'common_data.ai_tree.bt1801652',
    'common_data.ai_tree.bt1801976',
    'common_data.ai_tree.bt1801999',
    'common_data.ai_tree.bt1802331',
    'common_data.ai_tree.bt1802836',
    'common_data.ai_tree.bt1802837',
    'common_data.ai_tree.bt1802838',
    'common_data.ai_tree.bt1802839',
    'common_data.ai_tree.bt1803495',
    'common_data.ai_tree.bt1803517',
    'common_data.ai_tree.bt1803518',
    'common_data.ai_tree.bt1803519',
    'common_data.ai_tree.bt1803520',
    'common_data.ai_tree.bt1803521',
    'common_data.ai_tree.bt1803934',
    'common_data.ai_tree.bt1804146',
    'common_data.ai_tree.bt1804300',
    'common_data.ai_tree.bt1804407',
    'common_data.ai_tree.bt1804543',
    'common_data.ai_tree.bt1805007',
    'common_data.ai_tree.bt1805382',
    'common_data.ai_tree.bt1805934',
    'common_data.ai_tree.bt1805935',
    'common_data.ai_tree.bt1805936',
    'common_data.ai_tree.bt1805937',
    'common_data.ai_tree.bt1805938',
    'common_data.ai_tree.bt1805939',
    'common_data.ai_tree.bt1805940',
    'common_data.ai_tree.bt1805941',
    'common_data.ai_tree.bt1806051',
    'common_data.ai_tree.bt1806052',
    'common_data.ai_tree.bt1806053',
    'common_data.ai_tree.bt1806054',
    'common_data.ai_tree.bt1806055',
    'common_data.ai_tree.bt1806056',
    'common_data.ai_tree.bt1806057',
    'common_data.ai_tree.bt1806127',
    'common_data.ai_tree.bt1806128',
    'common_data.ai_tree.bt1806129',
    'common_data.ai_tree.bt1806130',
    'common_data.ai_tree.bt1806131',
    'common_data.ai_tree.bt1806352',
    'common_data.ai_tree.bt1806353',
    'common_data.ai_tree.bt1806354',
    'common_data.ai_tree.bt1806355',
    'common_data.ai_tree.bt1806356',
    'common_data.ai_tree.bt1806357',
    'common_data.ai_tree.bt1806537',
    'common_data.ai_tree.bt1806549',
    'common_data.ai_tree.bt1806623',
    'common_data.ai_tree.bt1806667',
    'common_data.ai_tree.bt1806723',
    'common_data.ai_tree.bt1806753',
    'common_data.ai_tree.bt1806790',
    'common_data.ai_tree.bt1806937',
    'common_data.ai_tree.bt1806972',
    'common_data.ai_tree.bt1807015',
    'common_data.ai_tree.bt1807061',
    'common_data.ai_tree.bt1807092',
    'common_data.ai_tree.bt1807131',
    'common_data.ai_tree.bt1807170',
    'common_data.ai_tree.bt1807201',
    'common_data.ai_tree.bt1807217',
    'common_data.ai_tree.bt1807256',
    'common_data.ai_tree.bt1807301',
    'common_data.ai_tree.bt1807372',
    'common_data.ai_tree.bt1807440',
    'common_data.ai_tree.bt1807471',
    'common_data.ai_tree.bt1807538',
    'common_data.ai_tree.bt1807569',
    'common_data.ai_tree.bt1807672',
    'common_data.ai_tree.bt1807837',
    'common_data.ai_tree.bt1808114',
    'common_data.ai_tree.bt1808538',
    'common_data.ai_tree.bt1808539',
    'common_data.ai_tree.bt1809355',
    'common_data.ai_tree.bt1809458',
    'common_data.ai_tree.bt1809512',
    'common_data.ai_tree.bt1809514',
    'common_data.ai_tree.bt1809515',
    'common_data.ai_tree.bt1809516',
    'common_data.ai_tree.bt1809517',
    'common_data.ai_tree.bt1809518',
    'common_data.ai_tree.bt1809519',
    'common_data.ai_tree.bt1809520',
    'common_data.ai_tree.bt1809524',
    'common_data.ai_tree.bt1810850',
    'common_data.ai_tree.bt1810980',
    'common_data.ai_tree.bt1811069',
    'common_data.ai_tree.bt1811363',
    'common_data.ai_tree.bt1811364',
    'common_data.ai_tree.bt1811365',
    'common_data.ai_tree.bt1811366',
    'common_data.ai_tree.bt1811367',
    'common_data.ai_tree.bt1811368',
    'common_data.ai_tree.bt1811369',
    'common_data.ai_tree.bt1811370',
    'common_data.ai_tree.bt1811371',
    'common_data.ai_tree.bt1811757',
    'common_data.ai_tree.bt1811758',
    'common_data.ai_tree.bt1811759',
    'common_data.ai_tree.bt1811760',
    'common_data.ai_tree.bt1811761',
    'common_data.ai_tree.bt1811762',
    'common_data.ai_tree.bt1811763',
    'common_data.ai_tree.bt1811764',
    'common_data.ai_tree.bt1811765',
    'common_data.ai_tree.bt1812048',
    'common_data.ai_tree.bt1812049',
    'common_data.ai_tree.bt1812050',
    'common_data.ai_tree.bt1812051',
    'common_data.ai_tree.bt1812052',
    'common_data.ai_tree.bt1812053',
    'common_data.ai_tree.bt1814002',
    'common_data.ai_tree.bt1814389',
    'common_data.ai_tree.bt1814390',
    'common_data.ai_tree.bt1814391',
    'common_data.ai_tree.bt1814392',
    'common_data.ai_tree.bt1814393',
    'common_data.ai_tree.bt1814394',
    'common_data.ai_tree.bt1814395',
    'common_data.ai_tree.bt1814396',
    'common_data.ai_tree.bt1814397',
    'common_data.ai_tree.bt1814802',
    'common_data.ai_tree.bt1815039',
    'common_data.ai_tree.bt1815040',
    'common_data.ai_tree.bt1815041',
    'common_data.ai_tree.bt1815042',
    'common_data.ai_tree.bt1815043',
    'common_data.ai_tree.bt1815044',
    'common_data.ai_tree.bt1815045',
    'common_data.ai_tree.bt1815046',
    'common_data.ai_tree.bt1815047',
    'common_data.ai_tree.bt1815669',
    'common_data.ai_tree.bt1815670',
    'common_data.ai_tree.bt1815671',
    'common_data.ai_tree.bt1815672',
    'common_data.ai_tree.bt1815673',
    'common_data.ai_tree.bt1815674',
    'common_data.ai_tree.bt1815675',
    'common_data.ai_tree.bt1815676',
    'common_data.ai_tree.bt1815677',
    'common_data.ai_tree.bt1816124',
    'common_data.ai_tree.bt1816192',
    'common_data.ai_tree.bt1816268',
    'common_data.ai_tree.bt1816317',
    'common_data.ai_tree.bt1816335',
    'common_data.ai_tree.bt1816390',
    'common_data.ai_tree.bt1816498',
    'common_data.ai_tree.bt1816537',
    'common_data.ai_tree.bt1816639',
    'common_data.ai_tree.bt1816694',
    'common_data.ai_tree.bt1816696',
    'common_data.ai_tree.bt1816856',
    'common_data.ai_tree.bt1816917',
    'common_data.ai_tree.bt1816918',
    'common_data.ai_tree.bt1817030',
    'common_data.ai_tree.bt1817047',
    'common_data.ai_tree.bt1817121',
    'common_data.ai_tree.bt1817479',
    'common_data.ai_tree.bt1817501',
    'common_data.ai_tree.bt1817684',
    'common_data.ai_tree.bt1817685',
    'common_data.ai_tree.bt1817686',
    'common_data.ai_tree.bt1817688',
    'common_data.ai_tree.bt1817689',
    'common_data.ai_tree.bt1817690',
    'common_data.ai_tree.bt1819195',
    'common_data.ai_tree.bt1819644',
    'common_data.ai_tree.bt1819928',
    'common_data.ai_tree.bt1819936',
    'common_data.ai_tree.bt1819937',
    'common_data.ai_tree.bt1819938',
    'common_data.ai_tree.bt1819939',
    'common_data.ai_tree.bt1819940',
    'common_data.ai_tree.bt1819941',
    'common_data.ai_tree.bt1819942',
    'common_data.ai_tree.bt1819943',
    'common_data.ai_tree.bt1819944',
    'common_data.ai_tree.bt1820084',
    'common_data.ai_tree.bt1820275',
    'common_data.ai_tree.bt1820382',
    'common_data.ai_tree.bt1820719',
    'common_data.ai_tree.bt1820720',
    'common_data.ai_tree.bt1820721',
    'common_data.ai_tree.bt1820722',
    'common_data.ai_tree.bt1820723',
    'common_data.ai_tree.bt1820724',
    'common_data.ai_tree.bt1820725',
    'common_data.ai_tree.bt1820726',
    'common_data.ai_tree.bt1820727',
    'common_data.ai_tree.bt1821861',
    'common_data.ai_tree.bt1821862',
    'common_data.ai_tree.bt1821863',
    'common_data.ai_tree.bt1821864',
    'common_data.ai_tree.bt1821865',
    'common_data.ai_tree.bt1821866',
    'common_data.ai_tree.bt1821867',
    'common_data.ai_tree.bt1821868',
    'common_data.ai_tree.bt1821869',
    'common_data.ai_tree.bt1822139',
    'common_data.ai_tree.bt1822288',
    'common_data.ai_tree.bt1822289',
    'common_data.ai_tree.bt1822290',
    'common_data.ai_tree.bt1822291',
    'common_data.ai_tree.bt1822292',
    'common_data.ai_tree.bt1822293',
    'common_data.ai_tree.bt1822294',
    'common_data.ai_tree.bt1822295',
    'common_data.ai_tree.bt1822296',
    'common_data.ai_tree.bt1822443',
    'common_data.ai_tree.bt1823773',
    'common_data.ai_tree.bt1823908',
    'common_data.ai_tree.bt1823909',
    'common_data.ai_tree.bt1823910',
    'common_data.ai_tree.bt1823911',
    'common_data.ai_tree.bt1823912',
    'common_data.ai_tree.bt1823913',
    'common_data.ai_tree.bt1823914',
    'common_data.ai_tree.bt1823915',
    'common_data.ai_tree.bt1823916',
    'common_data.ai_tree.bt1824205',
    'common_data.ai_tree.bt1824206',
    'common_data.ai_tree.bt1824208',
    'common_data.ai_tree.bt1824209',
    'common_data.ai_tree.bt1824210',
    'common_data.ai_tree.bt1824211',
    'common_data.ai_tree.bt1824212',
    'common_data.ai_tree.bt1824213',
    'common_data.ai_tree.bt1824220',
    'common_data.ai_tree.bt1824651',
    'common_data.ai_tree.bt1824652',
    'common_data.ai_tree.bt1824653',
    'common_data.ai_tree.bt1824654',
    'common_data.ai_tree.bt1824655',
    'common_data.ai_tree.bt1824656',
    'common_data.ai_tree.bt1824657',
    'common_data.ai_tree.bt1824658',
    'common_data.ai_tree.bt1824659',
    'common_data.ai_tree.bt1824687',
    'common_data.ai_tree.bt1824688',
    'common_data.ai_tree.bt1824689',
    'common_data.ai_tree.bt1824690',
    'common_data.ai_tree.bt1824691',
    'common_data.ai_tree.bt1824692',
    'common_data.ai_tree.bt1824693',
    'common_data.ai_tree.bt1824694',
    'common_data.ai_tree.bt1824695',
    'common_data.ai_tree.bt1824869',
    'common_data.ai_tree.bt1826405',
    'common_data.ai_tree.bt1826868',
    'common_data.ai_tree.bt1826869',
    'common_data.ai_tree.bt1826870',
    'common_data.ai_tree.bt1826871',
    'common_data.ai_tree.bt1826872',
    'common_data.ai_tree.bt1826873',
    'common_data.ai_tree.bt1826874',
    'common_data.ai_tree.bt1826875',
    'common_data.ai_tree.bt1826876',
    'common_data.ai_tree.bt1826954',
    'common_data.ai_tree.bt1827171',
    'common_data.ai_tree.bt1827210',
    'common_data.ai_tree.bt1827211',
    'common_data.ai_tree.bt1827212',
    'common_data.ai_tree.bt1827213',
    'common_data.ai_tree.bt1827214',
    'common_data.ai_tree.bt1827215',
    'common_data.ai_tree.bt1827216',
    'common_data.ai_tree.bt1827217',
    'common_data.ai_tree.bt1827218',
    'common_data.ai_tree.bt1827221',
    'common_data.ai_tree.bt1827646',
    'common_data.ai_tree.bt1827647',
    'common_data.ai_tree.bt1827648',
    'common_data.ai_tree.bt1827649',
    'common_data.ai_tree.bt1827650',
    'common_data.ai_tree.bt1827651',
    'common_data.ai_tree.bt1827652',
    'common_data.ai_tree.bt1827653',
    'common_data.ai_tree.bt1827654',
    'common_data.ai_tree.bt1828832',
    'common_data.ai_tree.bt1828902',
    'common_data.ai_tree.bt1828903',
    'common_data.ai_tree.bt1828904',
    'common_data.ai_tree.bt1828905',
    'common_data.ai_tree.bt1828906',
    'common_data.ai_tree.bt1828907',
    'common_data.ai_tree.bt1828908',
    'common_data.ai_tree.bt1828909',
    'common_data.ai_tree.bt1828910',
    'common_data.ai_tree.bt1829419',
    'common_data.ai_tree.bt1829420',
    'common_data.ai_tree.bt1829421',
    'common_data.ai_tree.bt1829422',
    'common_data.ai_tree.bt1829423',
    'common_data.ai_tree.bt1829424',
    'common_data.ai_tree.bt1829425',
    'common_data.ai_tree.bt1829426',
    'common_data.ai_tree.bt1829427',
    'common_data.ai_tree.bt1829628',
    'common_data.ai_tree.bt1829629',
    'common_data.ai_tree.bt1829630',
    'common_data.ai_tree.bt1829631',
    'common_data.ai_tree.bt1829632',
    'common_data.ai_tree.bt1829633',
    'common_data.ai_tree.bt1829634',
    'common_data.ai_tree.bt1829635',
    'common_data.ai_tree.bt1829636',
    'common_data.ai_tree.bt1829945',
    'common_data.ai_tree.bt1829946',
    'common_data.ai_tree.bt1829947',
    'common_data.ai_tree.bt1829948',
    'common_data.ai_tree.bt1829949',
    'common_data.ai_tree.bt1829950',
    'common_data.ai_tree.bt1829951',
    'common_data.ai_tree.bt1829952',
    'common_data.ai_tree.bt1829953',
    'common_data.ai_tree.bt1830367',
    'common_data.ai_tree.bt1830368',
    'common_data.ai_tree.bt1830369',
    'common_data.ai_tree.bt1830370',
    'common_data.ai_tree.bt1830371',
    'common_data.ai_tree.bt1830372',
    'common_data.ai_tree.bt1830373',
    'common_data.ai_tree.bt1830374',
    'common_data.ai_tree.bt1830375',
    'common_data.ai_tree.bt1830740',
    'common_data.ai_tree.bt1830741',
    'common_data.ai_tree.bt1830742',
    'common_data.ai_tree.bt1830743',
    'common_data.ai_tree.bt1830744',
    'common_data.ai_tree.bt1830745',
    'common_data.ai_tree.bt1830746',
    'common_data.ai_tree.bt1830747',
    'common_data.ai_tree.bt1830748',
    'common_data.ai_tree.bt1831826',
    'common_data.ai_tree.bt1831827',
    'common_data.ai_tree.bt1831828',
    'common_data.ai_tree.bt1831829',
    'common_data.ai_tree.bt1831830',
    'common_data.ai_tree.bt1831831',
    'common_data.ai_tree.bt1831832',
    'common_data.ai_tree.bt1831833',
    'common_data.ai_tree.bt1831834',
    'common_data.ai_tree.bt1831988',
    'common_data.ai_tree.bt1832140',
    'common_data.ai_tree.bt1900001',
    'common_data.ai_tree.bt1900055',
    'common_data.ai_tree.bt1900092',
    'common_data.ai_tree.bt1900095',
    'common_data.ai_tree.bt1900106',
    'common_data.ai_tree.bt1900112',
    'common_data.ai_tree.bt1900128',
    'common_data.ai_tree.bt1900152',
    'common_data.ai_tree.bt1900187',
    'common_data.ai_tree.bt200118',
    'common_data.ai_tree.bt200126',
    'common_data.ai_tree.bt200212',
    'common_data.ai_tree.bt200377',
    'common_data.ai_tree.bt200415',
    'common_data.ai_tree.bt200469',
    'common_data.ai_tree.bt200495',
    'common_data.ai_tree.bt200590',
    'common_data.ai_tree.bt200611',
    'common_data.ai_tree.bt200694',
    'common_data.ai_tree.bt200788',
    'common_data.ai_tree.bt200886',
    'common_data.ai_tree.bt200959',
    'common_data.ai_tree.bt201073',
    'common_data.ai_tree.bt201101',
    'common_data.ai_tree.bt201121',
    'common_data.ai_tree.bt201159',
    'common_data.ai_tree.bt201186',
    'common_data.ai_tree.bt201294',
    'common_data.ai_tree.bt201305',
    'common_data.ai_tree.bt201376',
    'common_data.ai_tree.bt201436',
    'common_data.ai_tree.bt201700',
    'common_data.ai_tree.bt201753',
    'common_data.ai_tree.bt201810',
    'common_data.ai_tree.bt201811',
    'common_data.ai_tree.bt201812',
    'common_data.ai_tree.bt201828',
    'common_data.ai_tree.bt202560',
    'common_data.ai_tree.bt202902',
    'common_data.ai_tree.bt202943',
    'common_data.ai_tree.bt203388',
    'common_data.ai_tree.bt203467',
    'common_data.ai_tree.bt203655',
    'common_data.ai_tree.bt204072',
    'common_data.ai_tree.bt204610',
    'common_data.ai_tree.bt205231',
    'common_data.ai_tree.bt205247',
    'common_data.ai_tree.bt205315',
    'common_data.ai_tree.bt205348',
    'common_data.ai_tree.bt205379',
    'common_data.ai_tree.bt205428',
    'common_data.ai_tree.bt205689',
    'common_data.ai_tree.bt205859',
    'common_data.ai_tree.bt205872',
    'common_data.ai_tree.bt205944',
    'common_data.ai_tree.bt205975',
    'common_data.ai_tree.bt206138',
    'common_data.ai_tree.bt206156',
    'common_data.ai_tree.bt206349',
    'common_data.ai_tree.bt206605',
    'common_data.ai_tree.bt206853',
    'common_data.ai_tree.bt206911',
    'common_data.ai_tree.bt206928',
    'common_data.ai_tree.bt207015',
    'common_data.ai_tree.bt207028',
    'common_data.ai_tree.bt207037',
    'common_data.ai_tree.bt207117',
    'common_data.ai_tree.bt207130',
    'common_data.ai_tree.bt207131',
    'common_data.ai_tree.bt207228',
    'common_data.ai_tree.bt207271',
    'common_data.ai_tree.bt207335',
    'common_data.ai_tree.bt207400',
    'common_data.ai_tree.bt207491',
    'common_data.ai_tree.bt207516',
    'common_data.ai_tree.bt207576',
    'common_data.ai_tree.bt207649',
    'common_data.ai_tree.bt207690',
    'common_data.ai_tree.bt207735',
    'common_data.ai_tree.bt207737',
    'common_data.ai_tree.bt207738',
    'common_data.ai_tree.bt207739',
    'common_data.ai_tree.bt207740',
    'common_data.ai_tree.bt207741',
    'common_data.ai_tree.bt207742',
    'common_data.ai_tree.bt207743',
    'common_data.ai_tree.bt207744',
    'common_data.ai_tree.bt207746',
    'common_data.ai_tree.bt207747',
    'common_data.ai_tree.bt207748',
    'common_data.ai_tree.bt207749',
    'common_data.ai_tree.bt207750',
    'common_data.ai_tree.bt207751',
    'common_data.ai_tree.bt207752',
    'common_data.ai_tree.bt207835',
    'common_data.ai_tree.bt207923',
    'common_data.ai_tree.bt207925',
    'common_data.ai_tree.bt207926',
    'common_data.ai_tree.bt207927',
    'common_data.ai_tree.bt207928',
    'common_data.ai_tree.bt207929',
    'common_data.ai_tree.bt207930',
    'common_data.ai_tree.bt207931',
    'common_data.ai_tree.bt207932',
    'common_data.ai_tree.bt208050',
    'common_data.ai_tree.bt208306',
    'common_data.ai_tree.bt208331',
    'common_data.ai_tree.bt208345',
    'common_data.ai_tree.bt208756',
    'common_data.ai_tree.bt208933',
    'common_data.ai_tree.bt208989',
    'common_data.ai_tree.bt300081',
    'common_data.ai_tree.bt300114',
    'common_data.ai_tree.bt300137',
    'common_data.ai_tree.bt300347',
    'common_data.ai_tree.bt304603',
    'common_data.ai_tree.bt307080',
    'common_data.ai_tree.bt316514',
    'common_data.ai_tree.bt317548',
    'common_data.ai_tree.bt318463',
    'common_data.ai_tree.bt318941',
    'common_data.ai_tree.bt318968',
    'common_data.ai_tree.bt319523',
    'common_data.ai_tree.bt319784',
    'common_data.ai_tree.bt400014',
    'common_data.ai_tree.bt400020',
    'common_data.ai_tree.bt400026',
    'common_data.ai_tree.bt400034',
    'common_data.ai_tree.bt400040',
    'common_data.ai_tree.bt400153',
    'common_data.ai_tree.bt400191',
    'common_data.ai_tree.bt400192',
    'common_data.ai_tree.bt400193',
    'common_data.ai_tree.bt400194',
    'common_data.ai_tree.bt400195',
    'common_data.ai_tree.bt400214',
    'common_data.ai_tree.bt400225',
    'common_data.ai_tree.bt400243',
    'common_data.ai_tree.bt400255',
    'common_data.ai_tree.bt500003',
    'common_data.ai_tree.bt500021',
    'common_data.ai_tree.bt500061',
    'common_data.ai_tree.bt500069',
    'common_data.ai_tree.bt500081',
    'common_data.ai_tree.bt500082',
    'common_data.ai_tree.bt500221',
    'common_data.ai_tree.bt500319',
    'common_data.ai_tree.bt500352',
    'common_data.ai_tree.bt500467',
    'common_data.ai_tree.bt501015',
    'common_data.ai_tree.bt501016',
    'common_data.ai_tree.bt501017',
    'common_data.ai_tree.bt501018',
    'common_data.ai_tree.bt501019',
    'common_data.ai_tree.bt501020',
    'common_data.ai_tree.bt501021',
    'common_data.ai_tree.bt501022',
    'common_data.ai_tree.bt501187',
    'common_data.ai_tree.bt501188',
    'common_data.ai_tree.bt501311',
    'common_data.ai_tree.bt501401',
    'common_data.ai_tree.bt501485',
    'common_data.ai_tree.bt501486',
    'common_data.ai_tree.bt501487',
    'common_data.ai_tree.bt501488',
    'common_data.ai_tree.bt501489',
    'common_data.ai_tree.bt501490',
    'common_data.ai_tree.bt501491',
    'common_data.ai_tree.bt501492',
    'common_data.ai_tree.bt501493',
    'common_data.ai_tree.bt501715',
    'common_data.ai_tree.bt501890',
    'common_data.ai_tree.bt502328',
    'common_data.ai_tree.bt502374',
    'common_data.ai_tree.bt502375',
    'common_data.ai_tree.bt502376',
    'common_data.ai_tree.bt502377',
    'common_data.ai_tree.bt502378',
    'common_data.ai_tree.bt502379',
    'common_data.ai_tree.bt502380',
    'common_data.ai_tree.bt502381',
    'common_data.ai_tree.bt502382',
    'common_data.ai_tree.bt503068',
    'common_data.ai_tree.bt503233',
    'common_data.ai_tree.bt503234',
    'common_data.ai_tree.bt503235',
    'common_data.ai_tree.bt503236',
    'common_data.ai_tree.bt503237',
    'common_data.ai_tree.bt503238',
    'common_data.ai_tree.bt503239',
    'common_data.ai_tree.bt503240',
    'common_data.ai_tree.bt503241',
    'common_data.ai_tree.bt503898',
    'common_data.ai_tree.bt503899',
    'common_data.ai_tree.bt503900',
    'common_data.ai_tree.bt503901',
    'common_data.ai_tree.bt503902',
    'common_data.ai_tree.bt503903',
    'common_data.ai_tree.bt503904',
    'common_data.ai_tree.bt503905',
    'common_data.ai_tree.bt503906',
    'common_data.ai_tree.bt504198',
    'common_data.ai_tree.bt504199',
    'common_data.ai_tree.bt504200',
    'common_data.ai_tree.bt504201',
    'common_data.ai_tree.bt504202',
    'common_data.ai_tree.bt504203',
    'common_data.ai_tree.bt504204',
    'common_data.ai_tree.bt504205',
    'common_data.ai_tree.bt504206',
    'common_data.ai_tree.bt504587',
    'common_data.ai_tree.bt504588',
    'common_data.ai_tree.bt504589',
    'common_data.ai_tree.bt504590',
    'common_data.ai_tree.bt504591',
    'common_data.ai_tree.bt504592',
    'common_data.ai_tree.bt504593',
    'common_data.ai_tree.bt504594',
    'common_data.ai_tree.bt504595',
    'common_data.ai_tree.bt505598',
    'common_data.ai_tree.bt505599',
    'common_data.ai_tree.bt505600',
    'common_data.ai_tree.bt505601',
    'common_data.ai_tree.bt505602',
    'common_data.ai_tree.bt505603',
    'common_data.ai_tree.bt506048',
    'common_data.ai_tree.bt506049',
    'common_data.ai_tree.bt506050',
    'common_data.ai_tree.bt506051',
    'common_data.ai_tree.bt506052',
    'common_data.ai_tree.bt506053',
    'common_data.ai_tree.bt506434',
    'common_data.ai_tree.bt506435',
    'common_data.ai_tree.bt506436',
    'common_data.ai_tree.bt506437',
    'common_data.ai_tree.bt506438',
    'common_data.ai_tree.bt506439',
    'common_data.ai_tree.bt506657',
    'common_data.ai_tree.bt506658',
    'common_data.ai_tree.bt506659',
    'common_data.ai_tree.bt506660',
    'common_data.ai_tree.bt506661',
    'common_data.ai_tree.bt506662',
    'common_data.ai_tree.bt506663',
    'common_data.ai_tree.bt506664',
    'common_data.ai_tree.bt506665',
    'common_data.ai_tree.bt506666',
    'common_data.ai_tree.bt506667',
    'common_data.ai_tree.bt506668',
    'common_data.ai_tree.bt507444',
    'common_data.ai_tree.bt507452',
    'common_data.ai_tree.bt507454',
    'common_data.ai_tree.bt507456',
    'common_data.ai_tree.bt507457',
    'common_data.ai_tree.bt507458',
    'common_data.ai_tree.bt507459',
    'common_data.ai_tree.bt507595',
    'common_data.ai_tree.bt507938',
    'common_data.ai_tree.bt508017',
    'common_data.ai_tree.bt508018',
    'common_data.ai_tree.bt508019',
    'common_data.ai_tree.bt508020',
    'common_data.ai_tree.bt508021',
    'common_data.ai_tree.bt508022',
    'common_data.ai_tree.bt508414',
    'common_data.ai_tree.bt508441',
    'common_data.ai_tree.bt508442',
    'common_data.ai_tree.bt508781',
    'common_data.ai_tree.bt508782',
    'common_data.ai_tree.bt508783',
    'common_data.ai_tree.bt508784',
    'common_data.ai_tree.bt508785',
    'common_data.ai_tree.bt508786',
    'common_data.ai_tree.bt508787',
    'common_data.ai_tree.bt509117',
    'common_data.ai_tree.bt509118',
    'common_data.ai_tree.bt509119',
    'common_data.ai_tree.bt509120',
    'common_data.ai_tree.bt509121',
    'common_data.ai_tree.bt509122',
    'common_data.ai_tree.bt509959',
    'common_data.ai_tree.bt510183',
    'common_data.ai_tree.bt510298',
    'common_data.ai_tree.bt510577',
    'common_data.ai_tree.bt510578',
    'common_data.ai_tree.bt510579',
    'common_data.ai_tree.bt510580',
    'common_data.ai_tree.bt510581',
    'common_data.ai_tree.bt510582',
    'common_data.ai_tree.bt510583',
    'common_data.ai_tree.bt510585',
    'common_data.ai_tree.bt510691',
    'common_data.ai_tree.bt510886',
    'common_data.ai_tree.bt510887',
    'common_data.ai_tree.bt510888',
    'common_data.ai_tree.bt510889',
    'common_data.ai_tree.bt510890',
    'common_data.ai_tree.bt510892',
    'common_data.ai_tree.bt510893',
    'common_data.ai_tree.bt510894',
    'common_data.ai_tree.bt511012',
    'common_data.ai_tree.bt511064',
    'common_data.ai_tree.bt511065',
    'common_data.ai_tree.bt511066',
    'common_data.ai_tree.bt511067',
    'common_data.ai_tree.bt511068',
    'common_data.ai_tree.bt511069',
    'common_data.ai_tree.bt511070',
    'common_data.ai_tree.bt511071',
    'common_data.ai_tree.bt511072',
    'common_data.ai_tree.bt511215',
    'common_data.ai_tree.bt511216',
    'common_data.ai_tree.bt511217',
    'common_data.ai_tree.bt511218',
    'common_data.ai_tree.bt511219',
    'common_data.ai_tree.bt511220',
    'common_data.ai_tree.bt511221',
    'common_data.ai_tree.bt511222',
    'common_data.ai_tree.bt511223',
    'common_data.ai_tree.bt511464',
    'common_data.ai_tree.bt511465',
    'common_data.ai_tree.bt511466',
    'common_data.ai_tree.bt511467',
    'common_data.ai_tree.bt511468',
    'common_data.ai_tree.bt511469',
    'common_data.ai_tree.bt511740',
    'common_data.ai_tree.bt511806',
    'common_data.ai_tree.bt511900',
    'common_data.ai_tree.bt511901',
    'common_data.ai_tree.bt511902',
    'common_data.ai_tree.bt511903',
    'common_data.ai_tree.bt511904',
    'common_data.ai_tree.bt511905',
    'common_data.ai_tree.bt512486',
    'common_data.ai_tree.bt512487',
    'common_data.ai_tree.bt512488',
    'common_data.ai_tree.bt512489',
    'common_data.ai_tree.bt512490',
    'common_data.ai_tree.bt512491',
    'common_data.ai_tree.bt512590',
    'common_data.ai_tree.bt512591',
    'common_data.ai_tree.bt512592',
    'common_data.ai_tree.bt512593',
    'common_data.ai_tree.bt512594',
    'common_data.ai_tree.bt512595',
    'common_data.ai_tree.bt512766',
    'common_data.ai_tree.bt512820',
    'common_data.ai_tree.bt512821',
    'common_data.ai_tree.bt512822',
    'common_data.ai_tree.bt512823',
    'common_data.ai_tree.bt512824',
    'common_data.ai_tree.bt512825',
    'common_data.ai_tree.bt512910',
    'common_data.ai_tree.bt512911',
    'common_data.ai_tree.bt512912',
    'common_data.ai_tree.bt512913',
    'common_data.ai_tree.bt512914',
    'common_data.ai_tree.bt512915',
    'common_data.ai_tree.bt513034',
    'common_data.ai_tree.bt513126',
    'common_data.ai_tree.bt513127',
    'common_data.ai_tree.bt513128',
    'common_data.ai_tree.bt513129',
    'common_data.ai_tree.bt513130',
    'common_data.ai_tree.bt513131',
    'common_data.ai_tree.bt513254',
    'common_data.ai_tree.bt513255',
    'common_data.ai_tree.bt513256',
    'common_data.ai_tree.bt513257',
    'common_data.ai_tree.bt513258',
    'common_data.ai_tree.bt513259',
    'common_data.ai_tree.bt513359',
    'common_data.ai_tree.bt513361',
    'common_data.ai_tree.bt513362',
    'common_data.ai_tree.bt513363',
    'common_data.ai_tree.bt513364',
    'common_data.ai_tree.bt513365',
    'common_data.ai_tree.bt513366',
    'common_data.ai_tree.bt513367',
    'common_data.ai_tree.bt513702',
    'common_data.ai_tree.bt513708',
    'common_data.ai_tree.bt513709',
    'common_data.ai_tree.bt600009',
    'common_data.ai_tree.bt600033',
    'common_data.ai_tree.bt600065',
    'common_data.ai_tree.bt700001',
    'common_data.ai_tree.bt700031',
    'common_data.ai_tree.bt700052',
    'common_data.ai_tree.bt700085',
    'common_data.ai_tree.bt700102',
    'common_data.ai_tree.bt700256',
    'common_data.ai_tree.bt700512',
    'common_data.ai_tree.bt700525',
    'common_data.ai_tree.bt700552',
    'common_data.ai_tree.bt700612',
    'common_data.ai_tree.bt700629',
    'common_data.ai_tree.bt700661',
    'common_data.ai_tree.bt700678',
    'common_data.ai_tree.bt700695',
    'common_data.ai_tree.bt700728',
    'common_data.ai_tree.bt700737',
    'common_data.ai_tree.bt700761',
    'common_data.ai_tree.bt700799',
    'common_data.ai_tree.bt700832',
    'common_data.ai_tree.bt700849',
    'common_data.ai_tree.bt700941',
    'common_data.ai_tree.bt700958',
    'common_data.ai_tree.bt701522',
    'common_data.ai_tree.bt701550',
    'common_data.ai_tree.bt701554',
    'common_data.ai_tree.bt701555',
    'common_data.ai_tree.bt701559',
    'common_data.ai_tree.bt701564',
    'common_data.ai_tree.bt701570',
    'common_data.ai_tree.bt701581',
    'common_data.ai_tree.bt701590',
    'common_data.ai_tree.bt701610',
    'common_data.ai_tree.bt701627',
    'common_data.ai_tree.bt701643',
    'common_data.ai_tree.bt701647',
    'common_data.ai_tree.bt701652',
    'common_data.ai_tree.bt701658',
    'common_data.ai_tree.bt701669',
    'common_data.ai_tree.bt701942',
    'common_data.ai_tree.bt702147',
    'common_data.ai_tree.bt702186',
    'common_data.ai_tree.bt702282',
    'common_data.ai_tree.bt702408',
    'common_data.ai_tree.bt702474',
    'common_data.ai_tree.bt703333',
    'common_data.ai_tree.bt703478',
    'common_data.ai_tree.bt703532',
    'common_data.ai_tree.bt703660',
    'common_data.ai_tree.bt703936',
    'common_data.ai_tree.bt703946',
    'common_data.ai_tree.bt704504',
    'common_data.ai_tree.bt704518',
    'common_data.ai_tree.bt704522',
    'common_data.ai_tree.bt704536',
    'common_data.ai_tree.bt704538',
    'common_data.ai_tree.bt704543',
    'common_data.ai_tree.bt704549',
    'common_data.ai_tree.bt704561',
    'common_data.ai_tree.bt704581',
    'common_data.ai_tree.bt704622',
    'common_data.ai_tree.bt704656',
    'common_data.ai_tree.bt704660',
    'common_data.ai_tree.bt704681',
    'common_data.ai_tree.bt704687',
    'common_data.ai_tree.bt704692',
    'common_data.ai_tree.bt704704',
    'common_data.ai_tree.bt704715',
    'common_data.ai_tree.bt704724',
    'common_data.ai_tree.bt704734',
    'common_data.ai_tree.bt704758',
    'common_data.ai_tree.bt704762',
    'common_data.ai_tree.bt704776',
    'common_data.ai_tree.bt704781',
    'common_data.ai_tree.bt704786',
    'common_data.ai_tree.bt704792',
    'common_data.ai_tree.bt704818',
    'common_data.ai_tree.bt704821',
    'common_data.ai_tree.bt704866',
    'common_data.ai_tree.bt704888',
    'common_data.ai_tree.bt704904',
    'common_data.ai_tree.bt704911',
    'common_data.ai_tree.bt704920',
    'common_data.ai_tree.bt704931',
    'common_data.ai_tree.bt704952',
    'common_data.ai_tree.bt704969',
    'common_data.ai_tree.bt704974',
    'common_data.ai_tree.bt704999',
    'common_data.ai_tree.bt705006',
    'common_data.ai_tree.bt705027',
    'common_data.ai_tree.bt705034',
    'common_data.ai_tree.bt705043',
    'common_data.ai_tree.bt705050',
    'common_data.ai_tree.bt705071',
    'common_data.ai_tree.bt705090',
    'common_data.ai_tree.bt705095',
    'common_data.ai_tree.bt705140',
    'common_data.ai_tree.bt705147',
    'common_data.ai_tree.bt705182',
    'common_data.ai_tree.bt705191',
    'common_data.ai_tree.bt705205',
    'common_data.ai_tree.bt705220',
    'common_data.ai_tree.bt705230',
    'common_data.ai_tree.bt705235',
    'common_data.ai_tree.bt705317',
    'common_data.ai_tree.bt705334',
    'common_data.ai_tree.bt705401',
    'common_data.ai_tree.bt705410',
    'common_data.ai_tree.bt705417',
    'common_data.ai_tree.bt705428',
    'common_data.ai_tree.bt705457',
    'common_data.ai_tree.bt705470',
    'common_data.ai_tree.bt705475',
    'common_data.ai_tree.bt705510',
    'common_data.ai_tree.bt705624',
    'common_data.ai_tree.bt705651',
    'common_data.ai_tree.bt705664',
    'common_data.ai_tree.bt705669',
    'common_data.ai_tree.bt705680',
    'common_data.ai_tree.bt705709',
    'common_data.ai_tree.bt705718',
    'common_data.ai_tree.bt705723',
    'common_data.ai_tree.bt705754',
    'common_data.ai_tree.bt705761',
    'common_data.ai_tree.bt705788',
    'common_data.ai_tree.bt705797',
    'common_data.ai_tree.bt705806',
    'common_data.ai_tree.bt705817',
    'common_data.ai_tree.bt705838',
    'common_data.ai_tree.bt705843',
    'common_data.ai_tree.bt705888',
    'common_data.ai_tree.bt705895',
    'common_data.ai_tree.bt705916',
    'common_data.ai_tree.bt705925',
    'common_data.ai_tree.bt705934',
    'common_data.ai_tree.bt705945',
    'common_data.ai_tree.bt705972',
    'common_data.ai_tree.bt705999',
    'common_data.ai_tree.bt706004',
    'common_data.ai_tree.bt706063',
    'common_data.ai_tree.bt706070',
    'common_data.ai_tree.bt706107',
    'common_data.ai_tree.bt706116',
    'common_data.ai_tree.bt706130',
    'common_data.ai_tree.bt706157',
    'common_data.ai_tree.bt706168',
    'common_data.ai_tree.bt706195',
    'common_data.ai_tree.bt706200',
    'common_data.ai_tree.bt706209',
    'common_data.ai_tree.bt706230',
    'common_data.ai_tree.bt706237',
    'common_data.ai_tree.bt706258',
    'common_data.ai_tree.bt706265',
    'common_data.ai_tree.bt706272',
    'common_data.ai_tree.bt706283',
    'common_data.ai_tree.bt706302',
    'common_data.ai_tree.bt706307',
    'common_data.ai_tree.bt706318',
    'common_data.ai_tree.bt706339',
    'common_data.ai_tree.bt706346',
    'common_data.ai_tree.bt706367',
    'common_data.ai_tree.bt706374',
    'common_data.ai_tree.bt706381',
    'common_data.ai_tree.bt706390',
    'common_data.ai_tree.bt706408',
    'common_data.ai_tree.bt706449',
    'common_data.ai_tree.bt706476',
    'common_data.ai_tree.bt706493',
    'common_data.ai_tree.bt706501',
    'common_data.ai_tree.bt706540',
    'common_data.ai_tree.bt706560',
    'common_data.ai_tree.bt706580',
    'common_data.ai_tree.bt706819',
    'common_data.ai_tree.bt706820',
    'common_data.ai_tree.bt706821',
    'common_data.ai_tree.bt706822',
    'common_data.ai_tree.bt706823',
    'common_data.ai_tree.bt706824',
    'common_data.ai_tree.bt706825',
    'common_data.ai_tree.bt706826',
    'common_data.ai_tree.bt706836',
    'common_data.ai_tree.bt706928',
    'common_data.ai_tree.bt706979',
    'common_data.ai_tree.bt706980',
    'common_data.ai_tree.bt706981',
    'common_data.ai_tree.bt706982',
    'common_data.ai_tree.bt706983',
    'common_data.ai_tree.bt706984',
    'common_data.ai_tree.bt707030',
    'common_data.ai_tree.bt707031',
    'common_data.ai_tree.bt707100',
    'common_data.ai_tree.bt707282',
    'common_data.ai_tree.bt707325',
    'common_data.ai_tree.bt707326',
    'common_data.ai_tree.bt707327',
    'common_data.ai_tree.bt707328',
    'common_data.ai_tree.bt707329',
    'common_data.ai_tree.bt707330',
    'common_data.ai_tree.bt707331',
    'common_data.ai_tree.bt707332',
    'common_data.ai_tree.bt707333',
    'common_data.ai_tree.bt708097',
    'common_data.ai_tree.bt708098',
    'common_data.ai_tree.bt708099',
    'common_data.ai_tree.bt708100',
    'common_data.ai_tree.bt708101',
    'common_data.ai_tree.bt708117',
    'common_data.ai_tree.bt708118',
    'common_data.ai_tree.bt708119',
    'common_data.ai_tree.bt708461',
    'common_data.ai_tree.bt708462',
    'common_data.ai_tree.bt708463',
    'common_data.ai_tree.bt708464',
    'common_data.ai_tree.bt708465',
    'common_data.ai_tree.bt708466',
    'common_data.ai_tree.bt708467',
    'common_data.ai_tree.bt708468',
    'common_data.ai_tree.bt708683',
    'common_data.ai_tree.bt708684',
    'common_data.ai_tree.bt708685',
    'common_data.ai_tree.bt800001',
    'common_data.ai_tree.bt800015',
    'common_data.ai_tree.bt800049',
    'common_data.ai_tree.bt800075',
    'common_data.ai_tree.bt800099',
    'common_data.ai_tree.bt800118',
    'common_data.ai_tree.bt904311',
    'common_data.ai_tree.bt904420',
    'common_data.ai_tree.bt904421',
    'common_data.ai_tree.bt904422',
    'common_data.ai_tree.bt904423',
    'common_data.ai_tree.bt904424',
    'common_data.ai_tree.bt904425',
    'common_data.ai_tree.bt904426',
    'common_data.ai_tree.bt904427',
    'common_data.ai_tree.bt904428',
    'common_data.ai_tree.bt904429',
    'common_data.ai_tree.bt904430',
    'common_data.ai_tree.bt904431',
    'common_data.ai_tree.bt904432',
    'common_data.ai_tree.bt904433',
    'common_data.ai_tree.bt904434',
    'common_data.ai_tree.bt904435',
    'common_data.ai_tree.bt904436',
    'common_data.ai_tree.bt904437',
    'common_data.ai_tree.bt904438',
    'common_data.ai_tree.bt904439',
    'common_data.ai_tree.bt904440',
    'common_data.ai_tree.bt904441',
    'common_data.ai_tree.bt904442',
    'common_data.ai_tree.bt904443',
    'common_data.ai_tree.bt904444',
    'common_data.ai_tree.bt904445',
    'common_data.ai_tree.bt904446',
    'common_data.ai_tree.bt904447',
    'common_data.ai_tree.bt904448',
    'common_data.ai_tree.bt904449',
    'common_data.ai_tree.bt904450',
    'common_data.ai_tree.bt904451',
    'common_data.ai_tree.bt904452',
    'common_data.ai_tree.bt904453',
    'common_data.ai_tree.bt904454',
    'common_data.ai_tree.bt904455',
    'common_data.ai_tree.bt904456',
    'common_data.ai_tree.bt904457',
    'common_data.ai_tree.bt904458',
    'common_data.ai_tree.bt904459',
    'common_data.ai_tree.bt904460',
    'common_data.ai_tree.bt904461',
    'common_data.ai_tree.bt904462',
    'common_data.ai_tree.bt904463',
    'common_data.ai_tree.bt904464',
    'common_data.ai_tree.bt904465',
    'common_data.ai_tree.bt904466',
    'common_data.ai_tree.bt904467',
    'common_data.ai_tree.bt904468',
    'common_data.ai_tree.bt904469',
    'common_data.ai_tree.bt904470',
    'common_data.ai_tree.bt904471',
    'common_data.ai_tree.bt904472',
    'common_data.ai_tree.bt904473',
    'common_data.ai_tree.bt904474',
    'common_data.ai_tree.bt904475',
    'common_data.ai_tree.bt904476',
    'common_data.ai_tree.bt904477',
    'common_data.ai_tree.bt904478',
    'common_data.ai_tree.bt904479',
    'common_data.ai_tree.bt904480',
    'common_data.ai_tree.bt904481',
    'common_data.ai_tree.bt904482',
    'common_data.ai_tree.bt904483',
    'common_data.ai_tree.bt904484',
    'common_data.ai_tree.bt904485',
    'common_data.ai_tree.bt904486',
    'common_data.ai_tree.bt904487',
    'common_data.ai_tree.bt904488',
    'common_data.ai_tree.bt904489',
    'common_data.ai_tree.bt904490',
    'common_data.ai_tree.bt904491',
    'common_data.ai_tree.bt904570',
    'common_data.ai_tree.bt904571',
    'common_data.ai_tree.bt904572',
    'common_data.ai_tree.bt904573',
    'common_data.ai_tree.bt904574',
    'common_data.ai_tree.bt904575',
    'common_data.ai_tree.bt904576',
    'common_data.ai_tree.bt904577',
    'common_data.ai_tree.bt904578',
    'common_data.ai_tree.bt904579',
    'common_data.ai_tree.bt904580',
    'common_data.ai_tree.bt905027',
    'common_data.ai_tree.bt905128',
    'common_data.ai_tree.bt905213',
    'common_data.ai_tree.bt905242',
    'common_data.ai_tree.bt905354',
    'common_data.ai_tree.bt905655',
    'common_data.ai_tree.bt905728',
    'common_data.ai_tree.bt905907',
    'common_data.ai_tree.bt907451',
    'common_data.ai_tree.bt907452',
    'common_data.ai_tree.bt907453',
    'common_data.ai_tree.bt907454',
    'common_data.ai_tree.bt907455',
    'common_data.ai_tree.bt907456',
    'common_data.ai_tree.bt907457',
    'common_data.ai_tree.bt907458',
    'common_data.ai_tree.bt907459',
    'common_data.ai_tree.bt907460',
    'common_data.ai_tree.bt907461',
    'common_data.ai_tree.bt907462',
    'common_data.ai_tree.bt907463',
    'common_data.ai_tree.bt907464',
    'common_data.ai_tree.bt907465',
    'common_data.ai_tree.bt907466',
    'common_data.ai_tree.bt907467',
    'common_data.ai_tree.bt907468',
    'common_data.ai_tree.bt907469',
    'common_data.ai_tree.bt907470',
    'common_data.ai_tree.bt910251',
    'common_data.ai_tree.bt911715',
    'common_data.ai_tree.bt911716',
    'common_data.ai_tree.bt911717',
    'common_data.ai_tree.bt911718',
    'common_data.ai_tree.bt911719',
    'common_data.ai_tree.bt911720',
    'common_data.ai_tree.bt911721',
    'common_data.ai_tree.bt911722',
    'common_data.ai_tree.bt911723',
    'common_data.ai_tree.bt911724',
    'common_data.ai_tree.bt911725',
    'common_data.ai_tree.bt911726',
    'common_data.ai_tree.bt911727',
    'common_data.ai_tree.bt911728',
    'common_data.ai_tree.bt911729',
    'common_data.ai_tree.bt911730',
    'common_data.ai_tree.bt911731',
    'common_data.ai_tree.bt911732',
    'common_data.ai_tree.bt911733',
    'common_data.ai_tree.bt911734',
    'common_data.ai_tree.bt911735',
    'common_data.ai_tree.bt911736',
    'common_data.ai_tree.bt911737',
    'common_data.ai_tree.bt911738',
    'common_data.ai_tree.bt911739',
    'common_data.ai_tree.bt911740',
    'common_data.ai_tree.bt911741',
    'common_data.ai_tree.bt911742',
    'common_data.ai_tree.bt911743',
    'common_data.ai_tree.bt911744',
    'common_data.ai_tree.bt911745',
    'common_data.ai_tree.bt911746',
    'common_data.ai_tree.bt911747',
    'common_data.ai_tree.bt911748',
    'common_data.ai_tree.bt911749',
    'common_data.ai_tree.bt911750',
    'common_data.ai_tree.bt911751',
    'common_data.ai_tree.bt911752',
    'common_data.ai_tree.bt911753',
    'common_data.ai_tree.bt911754',
    'common_data.ai_tree.bt911755',
    'common_data.ai_tree.bt911756',
    'common_data.ai_tree.bt911757',
    'common_data.ai_tree.bt911758',
    'common_data.ai_tree.bt911759',
    'common_data.ai_tree.bt911760',
    'common_data.ai_tree.bt911761',
    'common_data.ai_tree.bt911762',
    'common_data.ai_tree.bt911763',
    'common_data.ai_tree.bt911764',
    'common_data.ai_tree.bt911765',
    'common_data.ai_tree.bt911766',
    'common_data.ai_tree.bt911767',
    'common_data.ai_tree.bt911768',
    'common_data.ai_tree.bt911769',
    'common_data.ai_tree.bt911770',
    'common_data.ai_tree.bt911771',
    'common_data.ai_tree.bt911772',
    'common_data.ai_tree.bt911773',
    'common_data.ai_tree.bt911774',
    'common_data.ai_tree.bt911775',
    'common_data.ai_tree.bt911776',
    'common_data.ai_tree.bt911777',
    'common_data.ai_tree.bt911778',
    'common_data.ai_tree.bt911779',
    'common_data.ai_tree.bt911780',
    'common_data.ai_tree.bt911781',
    'common_data.ai_tree.bt911782',
    'common_data.ai_tree.bt911783',
    'common_data.ai_tree.bt911784',
    'common_data.ai_tree.bt911785',
    'common_data.ai_tree.bt911786',
    'common_data.ai_tree.bt911787',
    'common_data.ai_tree.bt911788',
    'common_data.ai_tree.bt911789',
    'common_data.ai_tree.bt911790',
    'common_data.ai_tree.bt911791',
    'common_data.ai_tree.bt911792',
    'common_data.ai_tree.bt911793',
    'common_data.ai_tree.bt911794',
    'common_data.ai_tree.bt911795',
    'common_data.ai_tree.bt911796',
    'common_data.ai_tree.bt911797',
    'common_data.ai_tree.bt911798',
    'common_data.ai_tree.bt911799',
    'common_data.ai_tree.bt911800',
    'common_data.ai_tree.bt911801',
    'common_data.ai_tree.bt911802',
    'common_data.ai_tree.bt911803',
    'common_data.ai_tree.bt911804',
    'common_data.ai_tree.bt911805',
    'common_data.ai_tree.bt911806',
    'common_data.ai_tree.bt911807',
    'common_data.ai_tree.bt911808',
    'common_data.ai_tree.bt911809',
    'common_data.ai_tree.bt911810',
    'common_data.ai_tree.bt911811',
    'common_data.ai_tree.bt911812',
    'common_data.ai_tree.bt911813',
    'common_data.ai_tree.bt911814',
    'common_data.ai_tree.bt911815',
    'common_data.ai_tree.bt911816',
    'common_data.ai_tree.bt911817',
    'common_data.ai_tree.bt911818',
    'common_data.ai_tree.bt911819',
    'common_data.ai_tree.bt911820',
    'common_data.ai_tree.bt911821',
    'common_data.ai_tree.bt911822',
    'common_data.ai_tree.bt911823',
    'common_data.ai_tree.bt911824',
    'common_data.ai_tree.bt911825',
    'common_data.ai_tree.bt911826',
    'common_data.ai_tree.bt911827',
    'common_data.ai_tree.bt911828',
    'common_data.ai_tree.bt911829',
    'common_data.ai_tree.bt911830',
    'common_data.ai_tree.bt911831',
    'common_data.ai_tree.bt911832',
    'common_data.ai_tree.bt911833',
    'common_data.ai_tree.bt911834',
    'common_data.ai_tree.bt911835',
    'common_data.ai_tree.bt911836',
    'common_data.ai_tree.bt911837',
    'common_data.ai_tree.bt911838',
    'common_data.ai_tree.bt911839',
    'common_data.ai_tree.bt911840',
    'common_data.ai_tree.bt911841',
    'common_data.ai_tree.bt911842',
    'common_data.ai_tree.bt911843',
    'common_data.ai_tree.bt911844',
    'common_data.ai_tree.bt911845',
    'common_data.ai_tree.bt911846',
    'common_data.ai_tree.bt911847',
    'common_data.ai_tree.bt911848',
    'common_data.ai_tree.bt911849',
    'common_data.ai_tree.bt911850',
    'common_data.ai_tree.bt911851',
    'common_data.ai_tree.bt911852',
    'common_data.ai_tree.bt911853',
    'common_data.ai_tree.bt911854',
    'common_data.ai_tree.bt911855',
    'common_data.ai_tree.bt911856',
    'common_data.ai_tree.bt911857',
    'common_data.ai_tree.bt911858',
    'common_data.ai_tree.bt911859',
    'common_data.ai_tree.bt911860',
    'common_data.ai_tree.bt911861',
    'common_data.ai_tree.bt911862',
    'common_data.ai_tree.bt911863',
    'common_data.ai_tree.bt911864',
    'common_data.ai_tree.bt911865',
    'common_data.ai_tree.bt911866',
    'common_data.ai_tree.bt911867',
    'common_data.ai_tree.bt911868',
    'common_data.ai_tree.bt911869',
    'common_data.ai_tree.bt911870',
    'common_data.ai_tree.bt911871',
    'common_data.ai_tree.bt911872',
    'common_data.ai_tree.bt911873',
    'common_data.ai_tree.bt911874',
    'common_data.ai_tree.bt911875',
    'common_data.ai_tree.bt911876',
    'common_data.ai_tree.bt911877',
    'common_data.ai_tree.bt911878',
    'common_data.ai_tree.bt911879',
    'common_data.ai_tree.bt911880',
    'common_data.ai_tree.bt911881',
    'common_data.ai_tree.bt911882',
    'common_data.ai_tree.bt911883',
    'common_data.ai_tree.bt911884',
    'common_data.ai_tree.bt911885',
    'common_data.ai_tree.bt911886',
    'common_data.ai_tree.bt911887',
    'common_data.ai_tree.bt911888',
    'common_data.ai_tree.bt911889',
    'common_data.ai_tree.bt911890',
    'common_data.ai_tree.bt911891',
    'common_data.ai_tree.bt911892',
    'common_data.ai_tree.bt911893',
    'common_data.ai_tree.bt911894',
    'common_data.ai_tree.bt911895',
    'common_data.ai_tree.bt911896',
    'common_data.ai_tree.bt911897',
    'common_data.ai_tree.bt911898',
    'common_data.ai_tree.bt911899',
    'common_data.ai_tree.bt911900',
    'common_data.ai_tree.bt911901',
    'common_data.ai_tree.bt911902',
    'common_data.ai_tree.bt911903',
    'common_data.ai_tree.bt911904',
    'common_data.ai_tree.bt911905',
    'common_data.ai_tree.bt911906',
    'common_data.ai_tree.bt911907',
    'common_data.ai_tree.bt911908',
    'common_data.ai_tree.bt911909',
    'common_data.ai_tree.bt911910',
    'common_data.ai_tree.bt911911',
    'common_data.ai_tree.bt911912',
    'common_data.ai_tree.bt911913',
    'common_data.ai_tree.bt911914',
    'common_data.ai_tree.bt911915',
    'common_data.ai_tree.bt911916',
    'common_data.ai_tree.bt911917',
    'common_data.ai_tree.bt911918',
    'common_data.ai_tree.bt914441',
    'common_data.ai_tree.bt914442',
    'common_data.ai_tree.bt914443',
    'common_data.ai_tree.bt914444',
    'common_data.ai_tree.bt914445',
    'common_data.ai_tree.bt914446',
    'common_data.ai_tree.bt914447',
    'common_data.ai_tree.bt914448',
    'common_data.ai_tree.bt914449',
    'common_data.ai_tree.bt914540',
    'common_data.ai_tree.bt914541',
    'common_data.ai_tree.bt914542',
    'common_data.ai_tree.bt914543',
    'common_data.ai_tree.bt914544',
    'common_data.ai_tree.bt914545',
    'common_data.ai_tree.bt914546',
    'common_data.ai_tree.bt914547',
    'common_data.ai_tree.bt914548',
    'common_data.ai_tree.bt914728',
    'common_data.ai_tree2.bt100001',
    'common_data.ai_tree2.bt100042',
    'common_data.ai_tree2.bt100255',
    'common_data.ai_tree2.bt100283',
    'common_data.ai_tree2.bt100322',
    'common_data.ai_tree2.bt100515',
    'common_data.ai_tree2.bt101180',
    'common_data.ai_tree2.bt101295',
    'common_data.ai_tree2.bt101511',
    'common_data.ai_tree2.bt101513',
    'common_data.ai_tree2.bt101515',
    'common_data.ai_tree2.bt101516',
    'common_data.ai_tree2.bt101519',
    'common_data.ai_tree2.bt101623',
    'common_data.ai_tree2.bt101655',
    'common_data.ai_tree2.bt101670',
    'common_data.ai_tree2.bt101692',
    'common_data.ai_tree2.bt101696',
    'common_data.ai_tree2.bt101738',
    'common_data.ai_tree2.bt101744',
    'common_data.ai_tree2.bt101773',
    'common_data.ai_tree2.bt101782',
    'common_data.ai_tree2.bt101788',
    'common_data.ai_tree2.bt101794',
    'common_data.ai_tree2.bt200118',
    'common_data.ai_tree2.bt200126',
    'common_data.ai_tree2.bt200212',
    'common_data.ai_tree2.bt200377',
    'common_data.ai_tree2.bt200415',
    'common_data.ai_tree2.bt200469',
    'common_data.ai_tree2.bt200495',
    'common_data.ai_tree2.bt200590',
    'common_data.ai_tree2.bt200611',
    'common_data.ai_tree2.bt200694',
    'common_data.ai_tree2.bt300081',
    'common_data.ai_tree2.bt300114',
    'common_data.ai_tree2.bt300137',
    'common_data.ai_tree2.bt400014',
    'common_data.ai_tree2.bt400020',
    'common_data.ai_tree2.bt400026',
    'common_data.ai_tree2.bt400034',
    'common_data.ai_tree2.bt400040',
    'common_data.ai_tree2.bt400153',
    'common_data.ai_tree2.bt400191',
    'common_data.ai_tree2.bt400192',
    'common_data.ai_tree2.bt400193',
    'common_data.ai_tree2.bt400194',
    'common_data.ai_tree2.bt400195',
    'common_data.ai_tree2.bt400214',
    'common_data.ai_tree2.bt400225',
    'common_data.ai_tree2.bt400243',
    'common_data.ai_tree2.bt400255',
    'common_data.ai_tree2.bt500003',
    'common_data.ai_tree2.bt500021',
    'common_data.ai_tree2.bt500061',
    'common_data.ai_tree2.bt500069',
    'common_data.ai_tree2.bt500081',
    'common_data.ai_tree2.bt500082',
    'common_data.ai_tree2.bt500221',
    'common_data.ai_tree2.bt500319',
    'common_data.ai_tree2.bt600009',
    'common_data.ai_tree_param_data',
    'common_data.ai_trigger_tree_data',
    'common_data.ai_vote_base_args_data',
    'common_data.ai_wild_data',
    'common_data.all_server_hero_rank_title_data',
    'common_data.anniversary_wheel_reward_data',
    'common_data.anniversary_wheel_share_reward_data',
    'common_data.annual_main_hall_base_data',
    'common_data.annual_main_hall_data',
    'common_data.anti_addiction_data',
    'common_data.app_channel_data',
    'common_data.april_fool_chat_name_data',
    'common_data.april_fool_hero_name_data',
    'common_data.april_fool_kill_tip_data',
    'common_data.assassin_567_data',
    'common_data.atk_box_data',
    'common_data.atk_box_rts_data',
    'common_data.attr_meta_data',
    'common_data.avatar_level_data',
    'common_data.avg_info_data',
    'common_data.award_item_data',
    'common_data.b33_drop_bundle_data',
    'common_data.b33_drop_bundle_data_S1',
    'common_data.b33_drop_bundle_data_S2',
    'common_data.b33_drop_data',
    'common_data.b33_drop_data_S1',
    'common_data.b33_drop_data_S2',
    'common_data.b33_monster_round_data',
    'common_data.b33_monster_round_data_S1',
    'common_data.b33_monster_round_data_S2',
    'common_data.backflow_match_shunt_data',
    'common_data.bag_sort_priority_data',
    'common_data.balance_background_data',
    'common_data.balance_blame_caption_data',
    'common_data.balance_complain_lexicon_data',
    'common_data.balance_generate_keyword_data',
    'common_data.balance_generate_news_data',
    'common_data.balance_hero_color_data',
    'common_data.balance_relation_data',
    'common_data.balance_role_color_data',
    'common_data.balance_role_play_data',
    'common_data.balance_score_calculation_data',
    'common_data.balance_show_model_data',
    'common_data.balance_slogan_data',
    'common_data.balance_ultimate_skill_data',
    'common_data.band_show_guess_data',
    'common_data.base_ai_battle_mode_correspondence_data',
    'common_data.basic_course_data',
    'common_data.battle33_design_data',
    'common_data.battle_33_achievement_data',
    'common_data.battle_33_ai_difficulty_buff_data',
    'common_data.battle_33_card_dealer_info_data',
    'common_data.battle_33_card_hero_icon_data',
    'common_data.battle_33_card_hero_info_data',
    'common_data.battle_33_card_player_ability_data',
    'common_data.battle_33_card_player_ability_extra_data',
    'common_data.battle_33_card_player_character_data',
    'common_data.battle_33_card_player_data',
    'common_data.battle_33_card_player_info_data',
    'common_data.battle_33_chance_occurrence_data',
    'common_data.battle_33_chance_occurrence_tip_rule_data',
    'common_data.battle_33_gold_data',
    'common_data.battle_33_hero_base_val_data',
    'common_data.battle_33_hero_base_val_data_S1',
    'common_data.battle_33_hero_id_data',
    'common_data.battle_33_hero_id_data_S1',
    'common_data.battle_33_hero_id_data_S2',
    'common_data.battle_33_hero_passive_skill_data',
    'common_data.battle_33_hero_pos_type_data',
    'common_data.battle_33_hero_type_pos_data',
    'common_data.battle_33_hero_val_range_data',
    'common_data.battle_33_round_data',
    'common_data.battle_33_round_data_S1',
    'common_data.battle_33_round_data_S2',
    'common_data.battle_33_spine_sfx_data',
    'common_data.battle_avatar_favorability_data',
    'common_data.battle_avatar_gold_exp_data',
    'common_data.battle_avatar_gold_exp_multiple_data',
    'common_data.battle_broadcaster_base_data',
    'common_data.battle_broadcaster_data',
    'common_data.battle_fashion_gold_multiple_data',
    'common_data.battle_field_gold_config_data',
    'common_data.battle_mode_born_buff_data',
    'common_data.battle_mode_data',
    'common_data.battle_nums_affect_shadow_score_cate1_data',
    'common_data.battle_nums_affect_shadow_score_data',
    'common_data.battle_open_time_data',
    'common_data.battle_prompt_data',
    'common_data.battle_random_unit_data',
    'common_data.battle_reward_activity_base_data',
    'common_data.battle_reward_activity_data',
    'common_data.battle_warning_tips_data',
    'common_data.battlepass_book_level_data',
    'common_data.battlepass_book_level_na_data',
    'common_data.battlepass_buy_data',
    'common_data.battlepass_challenge_activity_data_h52',
    'common_data.battlepass_challenge_activity_data_h52ea',
    'common_data.battlepass_challenge_activity_data_h52hmt',
    'common_data.battlepass_challenge_activity_data_h52naxx2gb',
    'common_data.battlepass_challenge_data',
    'common_data.battlepass_circle_data',
    'common_data.battlepass_exp_item_exchange_data',
    'common_data.battlepass_invitee_reward_data',
    'common_data.battlepass_inviter_reward_data',
    'common_data.battlepass_item_data',
    'common_data.battlepass_key_box_data',
    'common_data.battlepass_key_box_data_all',
    'common_data.battlepass_key_box_data_h52ea',
    'common_data.battlepass_key_box_data_h52hmt',
    'common_data.battlepass_key_box_data_h52naxx2gb',
    'common_data.battlepass_level_reward_data',
    'common_data.battlepass_level_reward_data_all',
    'common_data.battlepass_level_reward_data_h52naxx2gb',
    'common_data.battlepass_level_reward_ea_data',
    'common_data.battlepass_level_reward_hmt_data',
    'common_data.battlepass_next_reward_notify_data',
    'common_data.battlepass_param_data',
    'common_data.battlepass_score_exchange_data',
    'common_data.battlepass_spec_item_data',
    'common_data.battlepass_spec_item_init_data',
    'common_data.battlepass_week_activity_data',
    'common_data.battlepass_week_activity_data_h52',
    'common_data.battlepass_week_activity_data_h52ea',
    'common_data.battlepass_week_activity_data_h52hmt',
    'common_data.battlepass_week_activity_data_h52naxx2gb',
    'common_data.battlepass_week_exp_box_data',
    'common_data.battlepass_week_progress_data',
    'common_data.beginner_guide_ui_data',
    'common_data.behaviors.b00000',
    'common_data.behaviors.b00001',
    'common_data.behaviors.b00002',
    'common_data.behaviors.b00003',
    'common_data.behaviors.b00004',
    'common_data.behaviors.b00005',
    'common_data.behaviors.b00006',
    'common_data.behaviors.b00007',
    'common_data.behaviors.b00008',
    'common_data.behaviors.b00009',
    'common_data.behaviors.b00010',
    'common_data.behaviors.b00011',
    'common_data.behaviors.b00012',
    'common_data.behaviors.b00013',
    'common_data.behaviors.b00014',
    'common_data.behaviors.b00015',
    'common_data.behaviors.b00016',
    'common_data.behaviors.b00017',
    'common_data.behaviors.b00018',
    'common_data.behaviors.b00019',
    'common_data.behaviors.b00020',
    'common_data.behaviors.b00021',
    'common_data.behaviors.b00022',
    'common_data.behaviors.b00023',
    'common_data.behaviors.b00024',
    'common_data.behaviors.b00025',
    'common_data.behaviors.b00026',
    'common_data.behaviors.b00027',
    'common_data.behaviors.b00028',
    'common_data.behaviors.b00029',
    'common_data.behaviors.b00030',
    'common_data.behaviors.b00031',
    'common_data.behaviors.b00032',
    'common_data.behaviors.b00033',
    'common_data.behaviors.b00034',
    'common_data.behaviors.b00035',
    'common_data.behaviors.b00036',
    'common_data.behaviors.b00037',
    'common_data.behaviors.b00038',
    'common_data.behaviors.b00039',
    'common_data.behaviors.b00040',
    'common_data.behaviors.b00041',
    'common_data.behaviors.b00042',
    'common_data.behaviors.b00043',
    'common_data.behaviors.b00044',
    'common_data.behaviors.b00045',
    'common_data.behaviors.b00046',
    'common_data.behaviors.b00047',
    'common_data.behaviors.b00048',
    'common_data.behaviors.b00049',
    'common_data.behaviors.b00050',
    'common_data.behaviors.b00051',
    'common_data.behaviors.b00052',
    'common_data.behaviors.b00053',
    'common_data.behaviors.b00054',
    'common_data.behaviors.b00055',
    'common_data.behaviors.b00056',
    'common_data.behaviors.b00057',
    'common_data.behaviors.b00058',
    'common_data.behaviors.b00059',
    'common_data.behaviors.b00060',
    'common_data.behaviors.b00061',
    'common_data.behaviors.b00062',
    'common_data.behaviors.b00063',
    'common_data.behaviors.b00064',
    'common_data.behaviors.b00065',
    'common_data.behaviors.b00066',
    'common_data.behaviors.b00067',
    'common_data.behaviors.b00068',
    'common_data.behaviors.b00069',
    'common_data.behaviors.b00070',
    'common_data.behaviors.b00071',
    'common_data.behaviors.b00072',
    'common_data.behaviors.b00073',
    'common_data.behaviors.b00074',
    'common_data.behaviors.b00075',
    'common_data.behaviors.b00076',
    'common_data.behaviors.b00077',
    'common_data.behaviors.b00078',
    'common_data.behaviors.b00079',
    'common_data.behaviors.b00080',
    'common_data.behaviors.b00081',
    'common_data.behaviors.b00082',
    'common_data.behaviors.b00083',
    'common_data.behaviors.b00084',
    'common_data.behaviors.b00085',
    'common_data.behaviors.b00086',
    'common_data.behaviors.b00087',
    'common_data.behaviors.b00091',
    'common_data.behaviors.b00092',
    'common_data.behaviors.b00093',
    'common_data.behaviors.b00094',
    'common_data.behaviors.b00095',
    'common_data.behaviors.b00096',
    'common_data.behaviors.b00097',
    'common_data.behaviors.b00098',
    'common_data.behaviors.b00099',
    'common_data.behaviors.b00100',
    'common_data.behaviors.b00101',
    'common_data.behaviors.b00102',
    'common_data.behaviors.b00103',
    'common_data.behaviors.b00104',
    'common_data.behaviors.b00105',
    'common_data.behaviors.b00106',
    'common_data.behaviors.b00107',
    'common_data.behaviors.b00108',
    'common_data.behaviors.b00109',
    'common_data.behaviors.b00110',
    'common_data.behaviors.b00112',
    'common_data.behaviors.b00113',
    'common_data.behaviors.b00114',
    'common_data.behaviors.b00115',
    'common_data.behaviors.b00116',
    'common_data.behaviors.b00117',
    'common_data.behaviors.b00119',
    'common_data.behaviors.b00122',
    'common_data.behaviors.b00124',
    'common_data.behaviors.b00125',
    'common_data.behaviors.b00127',
    'common_data.behaviors.b00128',
    'common_data.behaviors.b00129',
    'common_data.behaviors.b00130',
    'common_data.behaviors.b00131',
    'common_data.behaviors.b00132',
    'common_data.behaviors.b00133',
    'common_data.behaviors.b00134',
    'common_data.behaviors.b00135',
    'common_data.behaviors.b00136',
    'common_data.behaviors.b00139',
    'common_data.behaviors.b00140',
    'common_data.behaviors.b00141',
    'common_data.behaviors.b00142',
    'common_data.behaviors.b00143',
    'common_data.behaviors.b00144',
    'common_data.behaviors.b00145',
    'common_data.behaviors.b00146',
    'common_data.behaviors.b00147',
    'common_data.behaviors.b00148',
    'common_data.behaviors.b00149',
    'common_data.behaviors.b00150',
    'common_data.behaviors.b00151',
    'common_data.behaviors.b00152',
    'common_data.behaviors.b00195',
    'common_data.behaviors.b00241',
    'common_data.behaviors.b00242',
    'common_data.behaviors.b00500',
    'common_data.behaviors.b00630',
    'common_data.behaviors.b01001',
    'common_data.behaviors.b01134',
    'common_data.behaviors.b01301',
    'common_data.behaviors.b01302',
    'common_data.behaviors.b01303',
    'common_data.behaviors.b01601',
    'common_data.behaviors.b01602',
    'common_data.behaviors.b02501',
    'common_data.behaviors.b05101',
    'common_data.behaviors.b05501',
    'common_data.behaviors.b06001',
    'common_data.behaviors.b06002',
    'common_data.behaviors.b06101',
    'common_data.behaviors.b06901',
    'common_data.behaviors.b08201',
    'common_data.behaviors.b08202',
    'common_data.behaviors.b09801',
    'common_data.behaviors.b09802',
    'common_data.behaviors.b09901',
    'common_data.behaviors.b100001',
    'common_data.behaviors.b100002',
    'common_data.behaviors.b100003',
    'common_data.behaviors.b100004',
    'common_data.behaviors.b100005',
    'common_data.behaviors.b100006',
    'common_data.behaviors.b100007',
    'common_data.behaviors.b100008',
    'common_data.behaviors.b100009',
    'common_data.behaviors.b10001',
    'common_data.behaviors.b10002',
    'common_data.behaviors.b10003',
    'common_data.behaviors.b10004',
    'common_data.behaviors.b10005',
    'common_data.behaviors.b10006',
    'common_data.behaviors.b10007',
    'common_data.behaviors.b10008',
    'common_data.behaviors.b10010',
    'common_data.behaviors.b10020',
    'common_data.behaviors.b10023',
    'common_data.behaviors.b10025',
    'common_data.behaviors.b10027',
    'common_data.behaviors.b10040',
    'common_data.behaviors.b10044',
    'common_data.behaviors.b10046',
    'common_data.behaviors.b10078',
    'common_data.behaviors.b10098',
    'common_data.behaviors.b10101',
    'common_data.behaviors.b10102',
    'common_data.behaviors.b10103',
    'common_data.behaviors.b10104',
    'common_data.behaviors.b10105',
    'common_data.behaviors.b10106',
    'common_data.behaviors.b10107',
    'common_data.behaviors.b10108',
    'common_data.behaviors.b10109',
    'common_data.behaviors.b10110',
    'common_data.behaviors.b10116',
    'common_data.behaviors.b10201',
    'common_data.behaviors.b10212',
    'common_data.behaviors.b10214',
    'common_data.behaviors.b10215',
    'common_data.behaviors.b10219',
    'common_data.behaviors.b10221',
    'common_data.behaviors.b10237',
    'common_data.behaviors.b10242',
    'common_data.behaviors.b10251',
    'common_data.behaviors.b10271',
    'common_data.behaviors.b10276',
    'common_data.behaviors.b11001',
    'common_data.behaviors.b11002',
    'common_data.behaviors.b11003',
    'common_data.behaviors.b11004',
    'common_data.behaviors.b11005',
    'common_data.behaviors.b11006',
    'common_data.behaviors.b11007',
    'common_data.behaviors.b11008',
    'common_data.behaviors.b11009',
    'common_data.behaviors.b11010',
    'common_data.behaviors.b11011',
    'common_data.behaviors.b11012',
    'common_data.behaviors.b11013',
    'common_data.behaviors.b11014',
    'common_data.behaviors.b11016',
    'common_data.behaviors.b11017',
    'common_data.behaviors.b11107',
    'common_data.behaviors.b11108',
    'common_data.behaviors.b11109',
    'common_data.behaviors.b11110',
    'common_data.behaviors.b11111',
    'common_data.behaviors.b11112',
    'common_data.behaviors.b11113',
    'common_data.behaviors.b11114',
    'common_data.behaviors.b11115',
    'common_data.behaviors.b11116',
    'common_data.behaviors.b11120',
    'common_data.behaviors.b11121',
    'common_data.behaviors.b11201',
    'common_data.behaviors.b11202',
    'common_data.behaviors.b11203',
    'common_data.behaviors.b11204',
    'common_data.behaviors.b11205',
    'common_data.behaviors.b11206',
    'common_data.behaviors.b11207',
    'common_data.behaviors.b11210',
    'common_data.behaviors.b11211',
    'common_data.behaviors.b11212',
    'common_data.behaviors.b11214',
    'common_data.behaviors.b11216',
    'common_data.behaviors.b11217',
    'common_data.behaviors.b11401',
    'common_data.behaviors.b11402',
    'common_data.behaviors.b11403',
    'common_data.behaviors.b11404',
    'common_data.behaviors.b115001',
    'common_data.behaviors.b13301',
    'common_data.behaviors.b19999',
    'common_data.behaviors.b20001',
    'common_data.behaviors.b20002',
    'common_data.behaviors.b20003',
    'common_data.behaviors.b20004',
    'common_data.behaviors.b20005',
    'common_data.behaviors.b20006',
    'common_data.behaviors.b20007',
    'common_data.behaviors.b20008',
    'common_data.behaviors.b20009',
    'common_data.behaviors.b21003',
    'common_data.behaviors.b22003',
    'common_data.behaviors.b30001',
    'common_data.behaviors.b30002',
    'common_data.behaviors.b31000',
    'common_data.behaviors.b31001',
    'common_data.behaviors.b31002',
    'common_data.behaviors.b31003',
    'common_data.behaviors.b31004',
    'common_data.behaviors.b32000',
    'common_data.behaviors.b32001',
    'common_data.behaviors.b32002',
    'common_data.behaviors.b32003',
    'common_data.behaviors.b33000',
    'common_data.behaviors.b33001',
    'common_data.behaviors.b33002',
    'common_data.behaviors.b34000',
    'common_data.behaviors.b34001',
    'common_data.behaviors.b34002',
    'common_data.behaviors.b34003',
    'common_data.behaviors.b34010',
    'common_data.behaviors.b34011',
    'common_data.behaviors.b34012',
    'common_data.behaviors.b34013',
    'common_data.behaviors.b34020',
    'common_data.behaviors.b34021',
    'common_data.behaviors.b34022',
    'common_data.behaviors.b34023',
    'common_data.behaviors.b34100',
    'common_data.behaviors.b34101',
    'common_data.behaviors.b34200',
    'common_data.behaviors.b34201',
    'common_data.behaviors.b34202',
    'common_data.behaviors.b35000',
    'common_data.behaviors.b35001',
    'common_data.behaviors.b35002',
    'common_data.behaviors.b35003',
    'common_data.behaviors.b35010',
    'common_data.behaviors.b35011',
    'common_data.behaviors.b35012',
    'common_data.behaviors.b35013',
    'common_data.behaviors.b35066',
    'common_data.behaviors.b35100',
    'common_data.behaviors.b35101',
    'common_data.behaviors.b36000',
    'common_data.behaviors.b36003',
    'common_data.behaviors.b37000',
    'common_data.behaviors.b37003',
    'common_data.behaviors.b38000',
    'common_data.behaviors.b38003',
    'common_data.behaviors.b39000',
    'common_data.behaviors.b39003',
    'common_data.behaviors.b39004',
    'common_data.behaviors.b41001',
    'common_data.behaviors.b560001',
    'common_data.behaviors.b560002',
    'common_data.behaviors.b70001',
    'common_data.behaviors.b70002',
    'common_data.behaviors.b70003',
    'common_data.behaviors.b90002',
    'common_data.behaviors.b90004',
    'common_data.behaviors.b90026',
    'common_data.behaviors.b90040',
    'common_data.behaviors.h00000',
    'common_data.behaviors.h00086',
    'common_data.behaviors.print_dict',
    'common_data.behaviors.transform',
    'common_data.behaviors_33.b00000',
    'common_data.behaviors_33.b00001',
    'common_data.behaviors_33.b00002',
    'common_data.behaviors_33.b00003',
    'common_data.behaviors_33.b00004',
    'common_data.behaviors_33.b00005',
    'common_data.behaviors_33.b00006',
    'common_data.behaviors_33.b00007',
    'common_data.behaviors_33.b00008',
    'common_data.behaviors_33.b00009',
    'common_data.behaviors_33.b00010',
    'common_data.behaviors_33.b00011',
    'common_data.behaviors_33.b00012',
    'common_data.behaviors_33.b00013',
    'common_data.behaviors_33.b00014',
    'common_data.behaviors_33.b00015',
    'common_data.behaviors_33.b00016',
    'common_data.behaviors_33.b00017',
    'common_data.behaviors_33.b00018',
    'common_data.behaviors_33.b00019',
    'common_data.behaviors_33.b00020',
    'common_data.behaviors_33.b00021',
    'common_data.behaviors_33.b00022',
    'common_data.behaviors_33.b00023',
    'common_data.behaviors_33.b00024',
    'common_data.behaviors_33.b00025',
    'common_data.behaviors_33.b00026',
    'common_data.behaviors_33.b00027',
    'common_data.behaviors_33.b00028',
    'common_data.behaviors_33.b00029',
    'common_data.behaviors_33.b00030',
    'common_data.behaviors_33.b00031',
    'common_data.behaviors_33.b00032',
    'common_data.behaviors_33.b00033',
    'common_data.behaviors_33.b00034',
    'common_data.behaviors_33.b00035',
    'common_data.behaviors_33.b00036',
    'common_data.behaviors_33.b00037',
    'common_data.behaviors_33.b00038',
    'common_data.behaviors_33.b00039',
    'common_data.behaviors_33.b00040',
    'common_data.behaviors_33.b00041',
    'common_data.behaviors_33.b00042',
    'common_data.behaviors_33.b00043',
    'common_data.behaviors_33.b00044',
    'common_data.behaviors_33.b00045',
    'common_data.behaviors_33.b00046',
    'common_data.behaviors_33.b00047',
    'common_data.behaviors_33.b00048',
    'common_data.behaviors_33.b00049',
    'common_data.behaviors_33.b00050',
    'common_data.behaviors_33.b00051',
    'common_data.behaviors_33.b00052',
    'common_data.behaviors_33.b00053',
    'common_data.behaviors_33.b00054',
    'common_data.behaviors_33.b00055',
    'common_data.behaviors_33.b00056',
    'common_data.behaviors_33.b00057',
    'common_data.behaviors_33.b00058',
    'common_data.behaviors_33.b00059',
    'common_data.behaviors_33.b00060',
    'common_data.behaviors_33.b00061',
    'common_data.behaviors_33.b00062',
    'common_data.behaviors_33.b00063',
    'common_data.behaviors_33.b00064',
    'common_data.behaviors_33.b00065',
    'common_data.behaviors_33.b00066',
    'common_data.behaviors_33.b00067',
    'common_data.behaviors_33.b00068',
    'common_data.behaviors_33.b00069',
    'common_data.behaviors_33.b00070',
    'common_data.behaviors_33.b00071',
    'common_data.behaviors_33.b00072',
    'common_data.behaviors_33.b00073',
    'common_data.behaviors_33.b00074',
    'common_data.behaviors_33.b00075',
    'common_data.behaviors_33.b00076',
    'common_data.behaviors_33.b00077',
    'common_data.behaviors_33.b00078',
    'common_data.behaviors_33.b00079',
    'common_data.behaviors_33.b00080',
    'common_data.behaviors_33.b00081',
    'common_data.behaviors_33.b00082',
    'common_data.behaviors_33.b00083',
    'common_data.behaviors_33.b00084',
    'common_data.behaviors_33.b00085',
    'common_data.behaviors_33.b00086',
    'common_data.behaviors_33.b00087',
    'common_data.behaviors_33.b00091',
    'common_data.behaviors_33.b00092',
    'common_data.behaviors_33.b00093',
    'common_data.behaviors_33.b00094',
    'common_data.behaviors_33.b00095',
    'common_data.behaviors_33.b00096',
    'common_data.behaviors_33.b00097',
    'common_data.behaviors_33.b00098',
    'common_data.behaviors_33.b00099',
    'common_data.behaviors_33.b00100',
    'common_data.behaviors_33.b00101',
    'common_data.behaviors_33.b00102',
    'common_data.behaviors_33.b00103',
    'common_data.behaviors_33.b00104',
    'common_data.behaviors_33.b00105',
    'common_data.behaviors_33.b00106',
    'common_data.behaviors_33.b00107',
    'common_data.behaviors_33.b00108',
    'common_data.behaviors_33.b00109',
    'common_data.behaviors_33.b00110',
    'common_data.behaviors_33.b00112',
    'common_data.behaviors_33.b00113',
    'common_data.behaviors_33.b00114',
    'common_data.behaviors_33.b00115',
    'common_data.behaviors_33.b00116',
    'common_data.behaviors_33.b00117',
    'common_data.behaviors_33.b00119',
    'common_data.behaviors_33.b00122',
    'common_data.behaviors_33.b00124',
    'common_data.behaviors_33.b00125',
    'common_data.behaviors_33.b00127',
    'common_data.behaviors_33.b00128',
    'common_data.behaviors_33.b00129',
    'common_data.behaviors_33.b00130',
    'common_data.behaviors_33.b00131',
    'common_data.behaviors_33.b00132',
    'common_data.behaviors_33.b00133',
    'common_data.behaviors_33.b00134',
    'common_data.behaviors_33.b00135',
    'common_data.behaviors_33.b00136',
    'common_data.behaviors_33.b00139',
    'common_data.behaviors_33.b00140',
    'common_data.behaviors_33.b00141',
    'common_data.behaviors_33.b00142',
    'common_data.behaviors_33.b00143',
    'common_data.behaviors_33.b00144',
    'common_data.behaviors_33.b00145',
    'common_data.behaviors_33.b00146',
    'common_data.behaviors_33.b00149',
    'common_data.behaviors_33.b00150',
    'common_data.behaviors_33.b00151',
    'common_data.behaviors_33.b00152',
    'common_data.behaviors_33.b00195',
    'common_data.behaviors_33.b07901',
    'common_data.behaviors_33.b08202',
    'common_data.behaviors_imba.b00000',
    'common_data.behaviors_imba.b00001',
    'common_data.behaviors_imba.b00002',
    'common_data.behaviors_imba.b00003',
    'common_data.behaviors_imba.b00004',
    'common_data.behaviors_imba.b00005',
    'common_data.behaviors_imba.b00006',
    'common_data.behaviors_imba.b00007',
    'common_data.behaviors_imba.b00008',
    'common_data.behaviors_imba.b00009',
    'common_data.behaviors_imba.b00010',
    'common_data.behaviors_imba.b00011',
    'common_data.behaviors_imba.b00012',
    'common_data.behaviors_imba.b00013',
    'common_data.behaviors_imba.b00014',
    'common_data.behaviors_imba.b00015',
    'common_data.behaviors_imba.b00016',
    'common_data.behaviors_imba.b00017',
    'common_data.behaviors_imba.b00018',
    'common_data.behaviors_imba.b00019',
    'common_data.behaviors_imba.b00020',
    'common_data.behaviors_imba.b00021',
    'common_data.behaviors_imba.b00022',
    'common_data.behaviors_imba.b00023',
    'common_data.behaviors_imba.b00024',
    'common_data.behaviors_imba.b00025',
    'common_data.behaviors_imba.b00026',
    'common_data.behaviors_imba.b00027',
    'common_data.behaviors_imba.b00028',
    'common_data.behaviors_imba.b00029',
    'common_data.behaviors_imba.b00030',
    'common_data.behaviors_imba.b00031',
    'common_data.behaviors_imba.b00032',
    'common_data.behaviors_imba.b00033',
    'common_data.behaviors_imba.b00034',
    'common_data.behaviors_imba.b00035',
    'common_data.behaviors_imba.b00036',
    'common_data.behaviors_imba.b00037',
    'common_data.behaviors_imba.b00038',
    'common_data.behaviors_imba.b00039',
    'common_data.behaviors_imba.b00040',
    'common_data.behaviors_imba.b00041',
    'common_data.behaviors_imba.b00042',
    'common_data.behaviors_imba.b00043',
    'common_data.behaviors_imba.b00044',
    'common_data.behaviors_imba.b00045',
    'common_data.behaviors_imba.b00046',
    'common_data.behaviors_imba.b00047',
    'common_data.behaviors_imba.b00048',
    'common_data.behaviors_imba.b00049',
    'common_data.behaviors_imba.b00050',
    'common_data.behaviors_imba.b00051',
    'common_data.behaviors_imba.b00052',
    'common_data.behaviors_imba.b00053',
    'common_data.behaviors_imba.b00054',
    'common_data.behaviors_imba.b00055',
    'common_data.behaviors_imba.b00056',
    'common_data.behaviors_imba.b00057',
    'common_data.behaviors_imba.b00058',
    'common_data.behaviors_imba.b00059',
    'common_data.behaviors_imba.b00060',
    'common_data.behaviors_imba.b00061',
    'common_data.behaviors_imba.b00062',
    'common_data.behaviors_imba.b00063',
    'common_data.behaviors_imba.b00064',
    'common_data.behaviors_imba.b00065',
    'common_data.behaviors_imba.b00066',
    'common_data.behaviors_imba.b00067',
    'common_data.behaviors_imba.b00068',
    'common_data.behaviors_imba.b00069',
    'common_data.behaviors_imba.b00070',
    'common_data.behaviors_imba.b00071',
    'common_data.behaviors_imba.b00072',
    'common_data.behaviors_imba.b00073',
    'common_data.behaviors_imba.b00074',
    'common_data.behaviors_imba.b00075',
    'common_data.behaviors_imba.b00076',
    'common_data.behaviors_imba.b00077',
    'common_data.behaviors_imba.b00078',
    'common_data.behaviors_imba.b00079',
    'common_data.behaviors_imba.b00080',
    'common_data.behaviors_imba.b00081',
    'common_data.behaviors_imba.b00083',
    'common_data.behaviors_imba.b00084',
    'common_data.behaviors_imba.b00085',
    'common_data.behaviors_imba.b00086',
    'common_data.behaviors_imba.b00087',
    'common_data.behaviors_imba.b00091',
    'common_data.behaviors_imba.b00092',
    'common_data.behaviors_imba.b00093',
    'common_data.behaviors_imba.b00094',
    'common_data.behaviors_imba.b00095',
    'common_data.behaviors_imba.b00096',
    'common_data.behaviors_imba.b00097',
    'common_data.behaviors_imba.b00098',
    'common_data.behaviors_imba.b00099',
    'common_data.behaviors_imba.b00100',
    'common_data.behaviors_imba.b00103',
    'common_data.behaviors_imba.b00104',
    'common_data.behaviors_imba.b00195',
    'common_data.behaviors_imba.b01001',
    'common_data.behaviors_imba.b01301',
    'common_data.behaviors_imba.b01302',
    'common_data.behaviors_imba.b01303',
    'common_data.behaviors_imba.b01601',
    'common_data.behaviors_imba.b01602',
    'common_data.behaviors_imba.b02501',
    'common_data.behaviors_imba.b05101',
    'common_data.behaviors_imba.b05501',
    'common_data.behaviors_imba.b06001',
    'common_data.behaviors_imba.b06002',
    'common_data.behaviors_imba.b06101',
    'common_data.behaviors_imba.b06901',
    'common_data.behaviors_imba.b09801',
    'common_data.behaviors_imba.b09802',
    'common_data.behaviors_imba.b09901',
    'common_data.behaviors_imba.b10001',
    'common_data.behaviors_imba.b10002',
    'common_data.behaviors_imba.b10003',
    'common_data.behaviors_imba.b10004',
    'common_data.behaviors_imba.b10005',
    'common_data.behaviors_imba.b10006',
    'common_data.behaviors_imba.b10007',
    'common_data.behaviors_imba.b10008',
    'common_data.behaviors_imba.b10010',
    'common_data.behaviors_imba.b10020',
    'common_data.behaviors_imba.b10023',
    'common_data.behaviors_imba.b10025',
    'common_data.behaviors_imba.b10027',
    'common_data.behaviors_imba.b10040',
    'common_data.behaviors_imba.b10044',
    'common_data.behaviors_imba.b10046',
    'common_data.behaviors_imba.b10078',
    'common_data.behaviors_imba.b10098',
    'common_data.behaviors_imba.b10101',
    'common_data.behaviors_imba.b10102',
    'common_data.behaviors_imba.b10103',
    'common_data.behaviors_imba.b10104',
    'common_data.behaviors_imba.b10105',
    'common_data.behaviors_imba.b10106',
    'common_data.behaviors_imba.b10107',
    'common_data.behaviors_imba.b10108',
    'common_data.behaviors_imba.b10109',
    'common_data.behaviors_imba.b10110',
    'common_data.behaviors_imba.b10116',
    'common_data.behaviors_imba.b10201',
    'common_data.behaviors_imba.b10212',
    'common_data.behaviors_imba.b10214',
    'common_data.behaviors_imba.b10215',
    'common_data.behaviors_imba.b10219',
    'common_data.behaviors_imba.b10221',
    'common_data.behaviors_imba.b10237',
    'common_data.behaviors_imba.b10242',
    'common_data.behaviors_imba.b10251',
    'common_data.behaviors_imba.b10271',
    'common_data.behaviors_imba.b10276',
    'common_data.behaviors_imba.b11001',
    'common_data.behaviors_imba.b11002',
    'common_data.behaviors_imba.b11003',
    'common_data.behaviors_imba.b11004',
    'common_data.behaviors_imba.b11005',
    'common_data.behaviors_imba.b11006',
    'common_data.behaviors_imba.b11007',
    'common_data.behaviors_imba.b11008',
    'common_data.behaviors_imba.b11009',
    'common_data.behaviors_imba.b11010',
    'common_data.behaviors_imba.b11011',
    'common_data.behaviors_imba.b11012',
    'common_data.behaviors_imba.b11013',
    'common_data.behaviors_imba.b11014',
    'common_data.behaviors_imba.b11016',
    'common_data.behaviors_imba.b11017',
    'common_data.behaviors_imba.b11107',
    'common_data.behaviors_imba.b11108',
    'common_data.behaviors_imba.b11109',
    'common_data.behaviors_imba.b11110',
    'common_data.behaviors_imba.b11111',
    'common_data.behaviors_imba.b11112',
    'common_data.behaviors_imba.b11113',
    'common_data.behaviors_imba.b11114',
    'common_data.behaviors_imba.b11115',
    'common_data.behaviors_imba.b11116',
    'common_data.behaviors_imba.b19999',
    'common_data.behaviors_imba.b20001',
    'common_data.behaviors_imba.b20002',
    'common_data.behaviors_imba.b20003',
    'common_data.behaviors_imba.b20004',
    'common_data.behaviors_imba.b20005',
    'common_data.behaviors_imba.b20006',
    'common_data.behaviors_imba.b20007',
    'common_data.behaviors_imba.b20008',
    'common_data.behaviors_imba.b20009',
    'common_data.behaviors_imba.b21003',
    'common_data.behaviors_imba.b22003',
    'common_data.behaviors_imba.b30001',
    'common_data.behaviors_imba.b30002',
    'common_data.behaviors_imba.b31000',
    'common_data.behaviors_imba.b31001',
    'common_data.behaviors_imba.b31002',
    'common_data.behaviors_imba.b31003',
    'common_data.behaviors_imba.b31004',
    'common_data.behaviors_imba.b32000',
    'common_data.behaviors_imba.b32001',
    'common_data.behaviors_imba.b32002',
    'common_data.behaviors_imba.b32003',
    'common_data.behaviors_imba.b33000',
    'common_data.behaviors_imba.b33001',
    'common_data.behaviors_imba.b33002',
    'common_data.behaviors_imba.b34000',
    'common_data.behaviors_imba.b34001',
    'common_data.behaviors_imba.b34002',
    'common_data.behaviors_imba.b34003',
    'common_data.behaviors_imba.b34010',
    'common_data.behaviors_imba.b34011',
    'common_data.behaviors_imba.b34012',
    'common_data.behaviors_imba.b34013',
    'common_data.behaviors_imba.b34100',
    'common_data.behaviors_imba.b34101',
    'common_data.behaviors_imba.b35000',
    'common_data.behaviors_imba.b35001',
    'common_data.behaviors_imba.b35002',
    'common_data.behaviors_imba.b35003',
    'common_data.behaviors_imba.b35010',
    'common_data.behaviors_imba.b35011',
    'common_data.behaviors_imba.b35012',
    'common_data.behaviors_imba.b35013',
    'common_data.behaviors_imba.b35100',
    'common_data.behaviors_imba.b35101',
    'common_data.behaviors_imba.b36000',
    'common_data.behaviors_imba.b36003',
    'common_data.behaviors_imba.b37000',
    'common_data.behaviors_imba.b37003',
    'common_data.behaviors_imba.b38000',
    'common_data.behaviors_imba.b38003',
    'common_data.behaviors_imba.b39000',
    'common_data.behaviors_imba.b39003',
    'common_data.behaviors_imba.b70001',
    'common_data.behaviors_imba.b70002',
    'common_data.behaviors_imba.b70003',
    'common_data.behaviors_imba.b90002',
    'common_data.behaviors_imba.b90004',
    'common_data.behaviors_imba.b90026',
    'common_data.behaviors_imba.b90040',
    'common_data.behaviors_imba.print_dict',
    'common_data.behaviors_imba.transform',
    'common_data.bg_map_100x100',
    'common_data.birthday_data',
    'common_data.black_degree_by_player_nums_data',
    'common_data.black_degree_data',
    'common_data.blink_sfx_item_base_data',
    'common_data.blink_sfx_item_data',
    'common_data.blood_fashion_base_data',
    'common_data.blood_fashion_data',
    'common_data.bones_relationship_const_data',
    'common_data.bones_relationship_data',
    'common_data.bones_relationship_reward_data',
    'common_data.bones_relationship_start_sfx_data',
    'common_data.box_data',
    'common_data.bp_background_item_data',
    'common_data.bp_hero_pose_item_data',
    'common_data.buff',
    'common_data.buff_chicken',
    'common_data.buff_cpw',
    'common_data.buff_ct',
    'common_data.buff_data',
    'common_data.buff_field_data',
    'common_data.buff_hxw',
    'common_data.buff_qy',
    'common_data.buff_tb',
    'common_data.buff_ylq',
    'common_data.buff_zwc',
    'common_data.camp_battle_desc_tip_data',
    'common_data.camp_battle_points_reward_data',
    'common_data.camp_battle_random_reward_data',
    'common_data.camp_battle_rank_reward_data',
    'common_data.camp_battle_rank_reward_data_h52',
    'common_data.camp_battle_rank_reward_data_h52ea',
    'common_data.camp_battle_rank_reward_data_h52naxx2gb',
    'common_data.camp_battle_time_data',
    'common_data.camp_battle_win_reward_data',
    'common_data.card_awaken_data',
    'common_data.card_awaken_data_S1',
    'common_data.card_awaken_data_S2',
    'common_data.card_award_data',
    'common_data.card_hero_awaken_data',
    'common_data.card_player_character_data',
    'common_data.cartoon_chapter_main_data',
    'common_data.channel_daily_sign_data_h52',
    'common_data.chapter_event_info_base_data',
    'common_data.chapter_event_info_data',
    'common_data.chapter_event_info_data_h52naxx2gb',
    'common_data.chapter_event_info_hmt_base_data',
    'common_data.chapter_info_base_data',
    'common_data.chapter_info_data',
    'common_data.chapter_info_data_h52naxx2gb',
    'common_data.chapter_info_hmt_base_data',
    'common_data.chapter_task_info_base_data',
    'common_data.chapter_week_task_base_data',
    'common_data.chapter_week_task_data',
    'common_data.chapter_week_task_data_h52naxx2gb',
    'common_data.chapter_week_task_hmt_base_data',
    'common_data.chat_cd_setting_data',
    'common_data.chat_emoticon_config_data',
    'common_data.chat_msg_data',
    'common_data.chat_pop_item_base_data',
    'common_data.chat_pop_item_data',
    'common_data.chat_sens_word_data',
    'common_data.chicken_dinner_equip_info_data',
    'common_data.chicken_dinner_monster_generate',
    'common_data.chicken_dinner_safe_area_time',
    'common_data.chicken_hero_base_val_data',
    'common_data.chicken_hero_level_data',
    'common_data.chicken_hero_val_range_data',
    'common_data.christmas_server_reward_data',
    'common_data.christmas_total_progress_data',
    'common_data.cityskin_sfx_item_base_data',
    'common_data.cityskin_sfx_item_data',
    'common_data.club_ac_reward_data',
    'common_data.club_activity_data',
    'common_data.club_activity_team_add_data',
    'common_data.club_const_data',
    'common_data.club_extend_data',
    'common_data.club_hero_talk_data',
    'common_data.club_item_show_data',
    'common_data.club_level_data',
    'common_data.club_match_reward_data',
    'common_data.club_match_season_reward_data',
    'common_data.club_power_data',
    'common_data.club_refresh_cost_data',
    'common_data.club_role_reward_data',
    'common_data.club_school_data',
    'common_data.club_score_data',
    'common_data.club_season_activity_rank_reward_data',
    'common_data.club_season_score_rank_reward_data',
    'common_data.club_store_base_data',
    'common_data.club_store_data',
    'common_data.club_task_data',
    'common_data.club_task_desc_data',
    'common_data.club_week_activity_rank_reward_data',
    'common_data.color_configuration_1_data',
    'common_data.combat_prefab_data',
    'common_data.commander_power_data',
    'common_data.conjure_monster_data',
    'common_data.conjure_monster_setting_data',
    'common_data.const_data',
    'common_data.const_head_info',
    'common_data.const_newyear_2021_data',
    'common_data.const_wwise_event_names',
    'common_data.constant_loader',
    'common_data.contest_game_data',
    'common_data.contest_game_time_data',
    'common_data.contest_group2hero_icon_client_data',
    'common_data.contest_info_client_data',
    'common_data.contest_reward_client_data',
    'common_data.contest_rule_client_data',
    'common_data.contest_sign_up_data',
    'common_data.contest_tab_data',
    'common_data.continuous_kill_config_data',
    'common_data.coupon_data',
    'common_data.cues.b00125',
    'common_data.cues.c00000',
    'common_data.cues.c00001',
    'common_data.cues.c00002',
    'common_data.cues.c00003',
    'common_data.cues.c00004',
    'common_data.cues.c00005',
    'common_data.cues.c00006',
    'common_data.cues.c00007',
    'common_data.cues.c00008',
    'common_data.cues.c00010',
    'common_data.cues.c00011',
    'common_data.cues.c00012',
    'common_data.cues.c00013',
    'common_data.cues.c00014',
    'common_data.cues.c00015',
    'common_data.cues.c00016',
    'common_data.cues.c00017',
    'common_data.cues.c00018',
    'common_data.cues.c00019',
    'common_data.cues.c00020',
    'common_data.cues.c00021',
    'common_data.cues.c00022',
    'common_data.cues.c00023',
    'common_data.cues.c00024',
    'common_data.cues.c00025',
    'common_data.cues.c00026',
    'common_data.cues.c00027',
    'common_data.cues.c00028',
    'common_data.cues.c00029',
    'common_data.cues.c00030',
    'common_data.cues.c00031',
    'common_data.cues.c00032',
    'common_data.cues.c00033',
    'common_data.cues.c00034',
    'common_data.cues.c00035',
    'common_data.cues.c00036',
    'common_data.cues.c00037',
    'common_data.cues.c00038',
    'common_data.cues.c00039',
    'common_data.cues.c00040',
    'common_data.cues.c00041',
    'common_data.cues.c00042',
    'common_data.cues.c00043',
    'common_data.cues.c00044',
    'common_data.cues.c00045',
    'common_data.cues.c00046',
    'common_data.cues.c00047',
    'common_data.cues.c00048',
    'common_data.cues.c00049',
    'common_data.cues.c00050',
    'common_data.cues.c00051',
    'common_data.cues.c00052',
    'common_data.cues.c00053',
    'common_data.cues.c00054',
    'common_data.cues.c00055',
    'common_data.cues.c00056',
    'common_data.cues.c00057',
    'common_data.cues.c00058',
    'common_data.cues.c00059',
    'common_data.cues.c00060',
    'common_data.cues.c00061',
    'common_data.cues.c00062',
    'common_data.cues.c00063',
    'common_data.cues.c00064',
    'common_data.cues.c00065',
    'common_data.cues.c00066',
    'common_data.cues.c00067',
    'common_data.cues.c00068',
    'common_data.cues.c00069',
    'common_data.cues.c00070',
    'common_data.cues.c00071',
    'common_data.cues.c00072',
    'common_data.cues.c00073',
    'common_data.cues.c00074',
    'common_data.cues.c00075',
    'common_data.cues.c00076',
    'common_data.cues.c00077',
    'common_data.cues.c00078',
    'common_data.cues.c00079',
    'common_data.cues.c00080',
    'common_data.cues.c00081',
    'common_data.cues.c00082',
    'common_data.cues.c00083',
    'common_data.cues.c00084',
    'common_data.cues.c00085',
    'common_data.cues.c00086',
    'common_data.cues.c00087',
    'common_data.cues.c00092',
    'common_data.cues.c00093',
    'common_data.cues.c00094',
    'common_data.cues.c00095',
    'common_data.cues.c00096',
    'common_data.cues.c00097',
    'common_data.cues.c00098',
    'common_data.cues.c00099',
    'common_data.cues.c00100',
    'common_data.cues.c00101',
    'common_data.cues.c00102',
    'common_data.cues.c00103',
    'common_data.cues.c00104',
    'common_data.cues.c00105',
    'common_data.cues.c00106',
    'common_data.cues.c00107',
    'common_data.cues.c00108',
    'common_data.cues.c00109',
    'common_data.cues.c00110',
    'common_data.cues.c00112',
    'common_data.cues.c00113',
    'common_data.cues.c00114',
    'common_data.cues.c00115',
    'common_data.cues.c00116',
    'common_data.cues.c00117',
    'common_data.cues.c00119',
    'common_data.cues.c00122',
    'common_data.cues.c00124',
    'common_data.cues.c00125',
    'common_data.cues.c00127',
    'common_data.cues.c00128',
    'common_data.cues.c00129',
    'common_data.cues.c00130',
    'common_data.cues.c00131',
    'common_data.cues.c00132',
    'common_data.cues.c00133',
    'common_data.cues.c00134',
    'common_data.cues.c00135',
    'common_data.cues.c00136',
    'common_data.cues.c00139',
    'common_data.cues.c00140',
    'common_data.cues.c00141',
    'common_data.cues.c00142',
    'common_data.cues.c00143',
    'common_data.cues.c00144',
    'common_data.cues.c00145',
    'common_data.cues.c00146',
    'common_data.cues.c00147',
    'common_data.cues.c00148',
    'common_data.cues.c00149',
    'common_data.cues.c00150',
    'common_data.cues.c00151',
    'common_data.cues.c00152',
    'common_data.cues.c00241',
    'common_data.cues.c00242',
    'common_data.cues.c00500',
    'common_data.cues.c00630',
    'common_data.cues.c01001',
    'common_data.cues.c06001',
    'common_data.cues.c06002',
    'common_data.cues.c06101',
    'common_data.cues.c08201',
    'common_data.cues.c08202',
    'common_data.cues.c09801',
    'common_data.cues.c09901',
    'common_data.cues.c100004',
    'common_data.cues.c100005',
    'common_data.cues.c100006',
    'common_data.cues.c100007',
    'common_data.cues.c100008',
    'common_data.cues.c100009',
    'common_data.cues.c10002',
    'common_data.cues.c10003',
    'common_data.cues.c10006',
    'common_data.cues.c10007',
    'common_data.cues.c10010',
    'common_data.cues.c10020',
    'common_data.cues.c10023',
    'common_data.cues.c10025',
    'common_data.cues.c10027',
    'common_data.cues.c10040',
    'common_data.cues.c10044',
    'common_data.cues.c10046',
    'common_data.cues.c10078',
    'common_data.cues.c10098',
    'common_data.cues.c10103',
    'common_data.cues.c10104',
    'common_data.cues.c10106',
    'common_data.cues.c10116',
    'common_data.cues.c10201',
    'common_data.cues.c11006',
    'common_data.cues.c11007',
    'common_data.cues.c11008',
    'common_data.cues.c11107',
    'common_data.cues.c11108',
    'common_data.cues.c11115',
    'common_data.cues.c11116',
    'common_data.cues.c11206',
    'common_data.cues.c11207',
    'common_data.cues.c11210',
    'common_data.cues.c11211',
    'common_data.cues.c11212',
    'common_data.cues.c11214',
    'common_data.cues.c11216',
    'common_data.cues.c20001',
    'common_data.cues.c20003',
    'common_data.cues.c20005',
    'common_data.cues.c20007',
    'common_data.cues.c20009',
    'common_data.cues.c21003',
    'common_data.cues.c22003',
    'common_data.cues.c31000',
    'common_data.cues.c31001',
    'common_data.cues.c31002',
    'common_data.cues.c31003',
    'common_data.cues.c32003',
    'common_data.cues.c34023',
    'common_data.cues.c90002',
    'common_data.curves.damagenumber.damagenumber_myself_crit',
    'common_data.curves.damagenumber.damagenumber_myself_pysical',
    'common_data.curves.damagenumber.damagenumber_player_continue',
    'common_data.curves.damagenumber.damagenumber_player_crit',
    'common_data.curves.damagenumber.damagenumber_player_pysical',
    'common_data.curves.damagenumber.damagenumber_player_pysical_add',
    'common_data.curves.damagenumber.damagenumber_player_recover',
    'common_data.curves.shaderprop.h00018_bag_emissive_luminance',
    'common_data.custom_dye_emperor_slot_data',
    'common_data.custom_dye_high_model_data',
    'common_data.custom_dye_low_model_data',
    'common_data.custom_dye_slot_data',
    'common_data.custom_equip_color_list_data',
    'common_data.custom_equip_hero_color_data',
    'common_data.custom_gift_bag_crit_data',
    'common_data.custom_gift_bag_floor_data',
    'common_data.custom_gift_bag_prob_data',
    'common_data.custom_gift_bag_reset_data',
    'common_data.cute_battle_final_reward_data',
    'common_data.cute_battle_reward_data',
    'common_data.daily_report_player_data',
    'common_data.daily_report_sentence_data',
    'common_data.daily_reward_task_generate_data',
    'common_data.daily_task_const_data',
    'common_data.daily_task_data',
    'common_data.daily_task_generate_data',
    'common_data.daily_task_generate_data_h52',
    'common_data.daily_task_generate_data_h52ea',
    'common_data.daily_task_generate_data_h52hmt',
    'common_data.daily_task_generate_data_h52naxx2gb',
    'common_data.damage_attr_meta_data',
    'common_data.damage_data',
    'common_data.damage_formula_data',
    'common_data.damage_mode_data',
    'common_data.danmu_item_base_data',
    'common_data.danmu_item_data',
    'common_data.dark_match_rank_tol_data',
    'common_data.dark_room_judge_data',
    'common_data.data_type_defs',
    'common_data.day_activity_data',
    'common_data.dealer_voice_33_data',
    'common_data.death_record_config_data',
    'common_data.debugui_favorite_data',
    'common_data.designer_vote_addition_data',
    'common_data.designer_vote_data',
    'common_data.dice_data',
    'common_data.dice_pool_data',
    'common_data.dice_pool_template_data',
    'common_data.discipline_sfx_item_base_data',
    'common_data.discipline_sfx_item_data',
    'common_data.discount_activity_const_data',
    'common_data.discount_activity_data',
    'common_data.diy_hero_intensity_data',
    'common_data.diy_item_base_data',
    'common_data.door_god_icon_data',
    'common_data.double_card_data',
    'common_data.drop_kfc_trap_data',
    'common_data.dumped_data',
    'common_data.dungeon_aitree_data',
    'common_data.dungeon_config_data',
    'common_data.dungeon_texture_data',
    'common_data.dye_item_get_way_data',
    'common_data.dynamic_icon_data',
    'common_data.dynamic_match_rate_data',
    'common_data.easter_egg_ending_data',
    'common_data.easter_egg_ending_property_data',
    'common_data.easter_egg_feature_data',
    'common_data.easter_egg_level_data',
    'common_data.easter_egg_param_data',
    'common_data.easter_egg_property_data',
    'common_data.easter_egg_record_data',
    'common_data.easter_egg_reward_data',
    'common_data.easter_egg_title_data',
    'common_data.ejection_sfx_base_data',
    'common_data.ejection_sfx_data',
    'common_data.ejection_sfx_item_base_data',
    'common_data.ejection_sfx_item_data',
    'common_data.elo_k_data',
    'common_data.elo_k_weight_data',
    'common_data.emoticon_huli_data',
    'common_data.emoticon_item_data',
    'common_data.encourage_hero_slogan_data',
    'common_data.encourage_match_data',
    'common_data.encourage_tip_data',
    'common_data.entity_pool_data',
    'common_data.equip_sfx_item_base_data',
    'common_data.equipment_compose_data',
    'common_data.equipment_info_data',
    'common_data.equipment_recommend_data',
    'common_data.equipment_recommend_rts_data',
    'common_data.equipment_recommend_tag_data',
    'common_data.exam_data',
    'common_data.exam_nationday_data',
    'common_data.exam_nationday_reward_data',
    'common_data.exam_reward_data',
    'common_data.exchange_auto_add_data',
    'common_data.exchange_auto_add_data_h52',
    'common_data.exchange_auto_add_data_h52ea',
    'common_data.exchange_auto_add_data_h52naxx2gb',
    'common_data.exchange_dye_data',
    'common_data.exchange_dye_data_h52',
    'common_data.exchange_dye_data_h52ea',
    'common_data.exchange_dye_data_h52hmt',
    'common_data.exchange_dye_data_h52naxx2gb',
    'common_data.exchange_fashion_data',
    'common_data.exchange_fashion_data_h52',
    'common_data.exchange_fashion_data_h52ea',
    'common_data.exchange_fashion_data_h52hmt',
    'common_data.exchange_fashion_data_h52naxx2gb',
    'common_data.exchange_hero_data',
    'common_data.exchange_hero_data_h52',
    'common_data.exchange_hero_data_h52ea',
    'common_data.exchange_hero_data_h52hmt',
    'common_data.exchange_hero_data_h52naxx2gb',
    'common_data.exchange_money_data',
    'common_data.exchange_open_date_data',
    'common_data.exchange_open_date_data_h52',
    'common_data.exchange_open_date_data_h52ea',
    'common_data.exchange_open_date_data_h52naxx2gb',
    'common_data.exchange_parameter_data',
    'common_data.exchange_parameter_data_h52',
    'common_data.exchange_parameter_data_h52ea',
    'common_data.exchange_parameter_data_h52naxx2gb',
    'common_data.exchange_product_data',
    'common_data.exchange_product_data_h52',
    'common_data.exchange_product_data_h52ea',
    'common_data.exchange_product_data_h52naxx2gb',
    'common_data.exchange_rune_base_data',
    'common_data.exchange_rune_data',
    'common_data.exchange_wheel_data',
    'common_data.exchange_wheel_data_h52',
    'common_data.exchange_wheel_data_h52ea',
    'common_data.exchange_wheel_data_h52hmt',
    'common_data.exchange_wheel_data_h52naxx2gb',
    'common_data.exp_qualify_score_match_rule_data',
    'common_data.exp_qualify_score_rank_rule_data',
    'common_data.experience_server_sign_reward_data',
    'common_data.express_message_data',
    'common_data.fashion_items_data',
    'common_data.fashion_items_data_h52',
    'common_data.fashion_items_data_h52ea',
    'common_data.fashion_items_data_h52naxx2gb',
    'common_data.fashion_labels_data',
    'common_data.fashion_model_data',
    'common_data.fashion_taunt_data',
    'common_data.fashion_temp_items_data',
    'common_data.fast_top_qualify_data',
    'common_data.feature_cond_data',
    'common_data.feature_func_data',
    'common_data.feed_default_hot_tag_data',
    'common_data.feed_default_hot_tag_data_h52',
    'common_data.feed_default_hot_tag_data_h52ea',
    'common_data.feed_default_hot_tag_data_h52naxx2gb',
    'common_data.feed_official_tag_data',
    'common_data.feed_official_tag_data_h52',
    'common_data.feed_official_tag_data_h52ea',
    'common_data.feed_official_tag_data_h52naxx2gb',
    'common_data.fight_type_data',
    'common_data.firecracker_prob_data',
    'common_data.first_pay_base_data',
    'common_data.first_pay_data',
    'common_data.first_pay_reward_data',
    'common_data.formula_env',
    'common_data.formulas',
    'common_data.free_yuanbao_ad_data',
    'common_data.free_yuanbao_ios_data',
    'common_data.friend_recruit_const_data',
    'common_data.friend_recruit_game_reward_data_data',
    'common_data.friend_recruit_instruction_data',
    'common_data.friend_recruit_level_reward_data',
    'common_data.friend_recruit_login_reward_data',
    'common_data.friend_recruit_points_reward_data',
    'common_data.friend_recruit_recruitee_reward_data',
    'common_data.friend_recruit_recruiter_reward_data',
    'common_data.fs_33_hero_skill_icon_data',
    'common_data.fs_33_hero_skill_info_data',
    'common_data.fs_exp_data',
    'common_data.fs_level_data',
    'common_data.fs_skill_up_data',
    'common_data.fs_socket_offset_data',
    'common_data.fs_unit_data',
    'common_data.func_ele_category_data',
    'common_data.fzpk_newbie_guide_data',
    'common_data.general_field_data',
    'common_data.global_match_test_player_base_data',
    'common_data.global_match_test_player_data',
    'common_data.graffiti_item_data',
    'common_data.grow_fund_level_data',
    'common_data.grow_fund_para_data',
    'common_data.grow_fund_qualify_data',
    'common_data.grow_fund_task_data',
    'common_data.guess_center_exchange_data',
    'common_data.guide_data',
    'common_data.hand_ranking_prop_data',
    'common_data.hand_ranking_type_data',
    'common_data.hang_up_assist_attribute_para_data',
    'common_data.hang_up_attribute_para_data',
    'common_data.hang_up_boss_battle_para_data',
    'common_data.hang_up_boss_battle_process_data',
    'common_data.hang_up_boss_config_data',
    'common_data.hang_up_dungeon_data',
    'common_data.hang_up_dungeon_lvl_data',
    'common_data.hang_up_event_text_data',
    'common_data.hang_up_extra_para_data',
    'common_data.hang_up_favor_addition_data',
    'common_data.hang_up_play_hero_attribute_data',
    'common_data.hang_up_play_hero_lvl_data',
    'common_data.hang_up_pos_addition_data',
    'common_data.hang_up_random_word_data',
    'common_data.hangup_punish_args_data',
    'common_data.haste_sfx_item_base_data',
    'common_data.haste_sfx_item_data',
    'common_data.head_icon_frame_item_base_data',
    'common_data.head_icon_frame_item_data',
    'common_data.head_icon_item_base_data',
    'common_data.head_icon_item_data',
    'common_data.head_ui.poker.const_card_hero_ui',
    'common_data.head_ui.r1280.const_hero_ui',
    'common_data.head_ui.r1280.const_monster_ui',
    'common_data.head_ui.r1280.const_tower_ui',
    'common_data.head_ui.r1920.const_hero_ui',
    'common_data.head_ui.r1920.const_monster_ui',
    'common_data.head_ui.r1920.const_tower_ui',
    'common_data.head_ui_fx_params_data',
    'common_data.hero_audio_00008',
    'common_data.hero_audio_00010',
    'common_data.hero_audio_00012',
    'common_data.hero_audio_00013',
    'common_data.hero_audio_00014',
    'common_data.hero_audio_00015',
    'common_data.hero_audio_00016',
    'common_data.hero_audio_00017',
    'common_data.hero_audio_00018',
    'common_data.hero_audio_00019',
    'common_data.hero_audio_00020',
    'common_data.hero_audio_00021',
    'common_data.hero_audio_00022',
    'common_data.hero_audio_00023',
    'common_data.hero_audio_00024',
    'common_data.hero_audio_00025',
    'common_data.hero_audio_00026',
    'common_data.hero_audio_00027',
    'common_data.hero_audio_00028',
    'common_data.hero_audio_00029',
    'common_data.hero_audio_00030',
    'common_data.hero_audio_00031',
    'common_data.hero_audio_00032',
    'common_data.hero_audio_00033',
    'common_data.hero_audio_00034',
    'common_data.hero_audio_00035',
    'common_data.hero_audio_00036',
    'common_data.hero_audio_00037',
    'common_data.hero_audio_00038',
    'common_data.hero_audio_00039',
    'common_data.hero_audio_00040',
    'common_data.hero_audio_00041',
    'common_data.hero_audio_00042',
    'common_data.hero_audio_00043',
    'common_data.hero_audio_00044',
    'common_data.hero_audio_00045',
    'common_data.hero_audio_00046',
    'common_data.hero_audio_00047',
    'common_data.hero_audio_00048',
    'common_data.hero_audio_00049',
    'common_data.hero_audio_00050',
    'common_data.hero_audio_00051',
    'common_data.hero_audio_00052',
    'common_data.hero_audio_00053',
    'common_data.hero_audio_00054',
    'common_data.hero_audio_00055',
    'common_data.hero_audio_00056',
    'common_data.hero_audio_00057',
    'common_data.hero_audio_00058',
    'common_data.hero_audio_00059',
    'common_data.hero_audio_00060',
    'common_data.hero_audio_00061',
    'common_data.hero_audio_00062',
    'common_data.hero_audio_00063',
    'common_data.hero_audio_00064',
    'common_data.hero_audio_00065',
    'common_data.hero_audio_00066',
    'common_data.hero_audio_00067',
    'common_data.hero_audio_00068',
    'common_data.hero_audio_00069',
    'common_data.hero_audio_00070',
    'common_data.hero_audio_00071',
    'common_data.hero_audio_00072',
    'common_data.hero_audio_00073',
    'common_data.hero_audio_00074',
    'common_data.hero_audio_00075',
    'common_data.hero_audio_00076',
    'common_data.hero_audio_00077',
    'common_data.hero_audio_00078',
    'common_data.hero_audio_00079',
    'common_data.hero_audio_00080',
    'common_data.hero_audio_00081',
    'common_data.hero_audio_00082',
    'common_data.hero_audio_00083',
    'common_data.hero_audio_00084',
    'common_data.hero_audio_00085',
    'common_data.hero_audio_00086',
    'common_data.hero_audio_00087',
    'common_data.hero_audio_00088',
    'common_data.hero_audio_00089',
    'common_data.hero_audio_00090',
    'common_data.hero_audio_00091',
    'common_data.hero_audio_00092',
    'common_data.hero_audio_00093',
    'common_data.hero_audio_00094',
    'common_data.hero_audio_00095',
    'common_data.hero_audio_00096',
    'common_data.hero_audio_00097',
    'common_data.hero_audio_00098',
    'common_data.hero_audio_00099',
    'common_data.hero_audio_00100',
    'common_data.hero_audio_00101',
    'common_data.hero_audio_00102',
    'common_data.hero_audio_00103',
    'common_data.hero_audio_00104',
    'common_data.hero_audio_00105',
    'common_data.hero_audio_00106',
    'common_data.hero_audio_00107',
    'common_data.hero_audio_00108',
    'common_data.hero_audio_00109',
    'common_data.hero_audio_00110',
    'common_data.hero_audio_00111',
    'common_data.hero_audio_00112',
    'common_data.hero_audio_00113',
    'common_data.hero_audio_00114',
    'common_data.hero_audio_00115',
    'common_data.hero_audio_00116',
    'common_data.hero_audio_00117',
    'common_data.hero_audio_00118',
    'common_data.hero_audio_00119',
    'common_data.hero_audio_00120',
    'common_data.hero_audio_00121',
    'common_data.hero_audio_00122',
    'common_data.hero_audio_00123',
    'common_data.hero_audio_00124',
    'common_data.hero_audio_00125',
    'common_data.hero_audio_00126',
    'common_data.hero_audio_00127',
    'common_data.hero_audio_00128',
    'common_data.hero_audio_00129',
    'common_data.hero_audio_00130',
    'common_data.hero_audio_00131',
    'common_data.hero_audio_00132',
    'common_data.hero_audio_00133',
    'common_data.hero_audio_00134',
    'common_data.hero_audio_00135',
    'common_data.hero_audio_00136',
    'common_data.hero_audio_00137',
    'common_data.hero_audio_00138',
    'common_data.hero_audio_00139',
    'common_data.hero_audio_00140',
    'common_data.hero_audio_00141',
    'common_data.hero_audio_00142',
    'common_data.hero_audio_00143',
    'common_data.hero_audio_00144',
    'common_data.hero_audio_00145',
    'common_data.hero_audio_00146',
    'common_data.hero_audio_00147',
    'common_data.hero_audio_00148',
    'common_data.hero_audio_00149',
    'common_data.hero_audio_00150',
    'common_data.hero_audio_00151',
    'common_data.hero_audio_00152',
    'common_data.hero_audio_00153',
    'common_data.hero_available_data',
    'common_data.hero_awaken_data',
    'common_data.hero_awaken_data_cpw',
    'common_data.hero_awaken_data_ct',
    'common_data.hero_awaken_data_hxw',
    'common_data.hero_awaken_data_qy',
    'common_data.hero_awaken_data_tb',
    'common_data.hero_awaken_data_ylq',
    'common_data.hero_awaken_data_zwc',
    'common_data.hero_base_val_data',
    'common_data.hero_base_val_rts_data',
    'common_data.hero_basic_param_data',
    'common_data.hero_battle_vo_cd_data',
    'common_data.hero_battle_vo_data',
    'common_data.hero_built_in_tag_data',
    'common_data.hero_city_anim_data',
    'common_data.hero_city_vo_data',
    'common_data.hero_configurable_skill_data',
    'common_data.hero_configurable_skill_default_have_data',
    'common_data.hero_configurable_skill_recommend_data',
    'common_data.hero_dye_data',
    'common_data.hero_dye_data_h52',
    'common_data.hero_dye_data_h52ea',
    'common_data.hero_dye_data_h52hmt',
    'common_data.hero_dye_data_h52naxx2gb',
    'common_data.hero_emotion_data',
    'common_data.hero_energy_pool_data',
    'common_data.hero_fashion_albums_bg_data',
    'common_data.hero_fashion_albums_data',
    'common_data.hero_fashions_data',
    'common_data.hero_fashions_data_h52',
    'common_data.hero_fashions_data_h52ea',
    'common_data.hero_fashions_data_h52hmt',
    'common_data.hero_fashions_data_h52naxx2gb',
    'common_data.hero_favorability_common_text',
    'common_data.hero_favorability_gain_data',
    'common_data.hero_favorability_gain_limit_data',
    'common_data.hero_favorability_gift_data',
    'common_data.hero_favorability_image_pos_data',
    'common_data.hero_favorability_level_data',
    'common_data.hero_favorability_mail_data',
    'common_data.hero_favorability_resource_data',
    'common_data.hero_favorability_sync_data',
    'common_data.hero_highlight_data',
    'common_data.hero_honor_mvp_data',
    'common_data.hero_inbattle_vo_data',
    'common_data.hero_introduction_data',
    'common_data.hero_kill_exp_extra_data',
    'common_data.hero_kill_gold_exp_data',
    'common_data.hero_label_data',
    'common_data.hero_level_data',
    'common_data.hero_open_time_data',
    'common_data.hero_part_item_data',
    'common_data.hero_pass_activity_data',
    'common_data.hero_pass_gift_data',
    'common_data.hero_pass_gift_ea_data',
    'common_data.hero_pass_gift_hero_full_data',
    'common_data.hero_pass_gift_hmt_data',
    'common_data.hero_pass_gift_na_data',
    'common_data.hero_pass_lease_data',
    'common_data.hero_pass_price_data',
    'common_data.hero_passive_skill_data',
    'common_data.hero_pose_data',
    'common_data.hero_pose_flip',
    'common_data.hero_rank_season_time_data',
    'common_data.hero_rank_title_data',
    'common_data.hero_rate_common_para_data',
    'common_data.hero_rate_init_para_data',
    'common_data.hero_rate_score_qualify_adjust_data',
    'common_data.hero_rate_score_qualify_adjust_new_data',
    'common_data.hero_rate_team_five_data',
    'common_data.hero_rate_upgrade_para_data',
    'common_data.hero_recall_action_base_data',
    'common_data.hero_recall_action_data',
    'common_data.hero_restrain_level_up_voice',
    'common_data.hero_score_season_inherit_data',
    'common_data.hero_select_light_data',
    'common_data.hero_select_vo_client_data',
    'common_data.hero_select_vo_data',
    'common_data.hero_select_vo_ea_data',
    'common_data.hero_select_vo_na_data',
    'common_data.hero_show_color_data',
    'common_data.hero_show_color_data2',
    'common_data.hero_show_color_transition_data',
    'common_data.hero_skill_data',
    'common_data.hero_subtree_5V5_data',
    'common_data.hero_subtree_6V6_data',
    'common_data.hero_subtree_6V6_undercover_data',
    'common_data.hero_subtree_beginer_data',
    'common_data.hero_subtree_commander_data',
    'common_data.hero_subtree_data',
    'common_data.hero_subtree_dun11_data',
    'common_data.hero_subtree_dun13_data',
    'common_data.hero_subtree_dun4_training_data',
    'common_data.hero_subtree_dun8_data',
    'common_data.hero_subtree_fakematch_data',
    'common_data.hero_subtree_luandou_data',
    'common_data.hero_subtree_pressure_data',
    'common_data.hero_subtree_scuffle_data',
    'common_data.hero_subtree_solo_data',
    'common_data.hero_subtree_training83_data',
    'common_data.hero_subtree_training_data',
    'common_data.hero_subtree_warmfakematch_data',
    'common_data.hero_sundry_data',
    'common_data.hero_sustain_attack_def',
    'common_data.hero_temp_items_data',
    'common_data.hero_tips_data',
    'common_data.hero_val_range_data',
    'common_data.hero_version_adjust_data',
    'common_data.hero_versus_tips_data',
    'common_data.hero_vo_data',
    'common_data.hero_voice_item_data',
    'common_data.hero_zone_data',
    'common_data.heroes_33.h00000',
    'common_data.heroes_33.h00001',
    'common_data.heroes_33.h00002',
    'common_data.heroes_33.h00003',
    'common_data.heroes_33.h00004',
    'common_data.heroes_33.h00005',
    'common_data.heroes_33.h00006',
    'common_data.heroes_33.h00007',
    'common_data.heroes_33.h00008',
    'common_data.heroes_33.h00009',
    'common_data.heroes_33.h00010',
    'common_data.heroes_33.h00011',
    'common_data.heroes_33.h00012',
    'common_data.heroes_33.h00013',
    'common_data.heroes_33.h00014',
    'common_data.heroes_33.h00015',
    'common_data.heroes_33.h00016',
    'common_data.heroes_33.h00017',
    'common_data.heroes_33.h00018',
    'common_data.heroes_33.h00019',
    'common_data.heroes_33.h00020',
    'common_data.heroes_33.h00021',
    'common_data.heroes_33.h00022',
    'common_data.heroes_33.h00023',
    'common_data.heroes_33.h00024',
    'common_data.heroes_33.h00025',
    'common_data.heroes_33.h00026',
    'common_data.heroes_33.h00027',
    'common_data.heroes_33.h00028',
    'common_data.heroes_33.h00029',
    'common_data.heroes_33.h00030',
    'common_data.heroes_33.h00031',
    'common_data.heroes_33.h00032',
    'common_data.heroes_33.h00033',
    'common_data.heroes_33.h00034',
    'common_data.heroes_33.h00035',
    'common_data.heroes_33.h00036',
    'common_data.heroes_33.h00037',
    'common_data.heroes_33.h00038',
    'common_data.heroes_33.h00039',
    'common_data.heroes_33.h00040',
    'common_data.heroes_33.h00041',
    'common_data.heroes_33.h00042',
    'common_data.heroes_33.h00043',
    'common_data.heroes_33.h00044',
    'common_data.heroes_33.h00045',
    'common_data.heroes_33.h00046',
    'common_data.heroes_33.h00047',
    'common_data.heroes_33.h00048',
    'common_data.heroes_33.h00049',
    'common_data.heroes_33.h00050',
    'common_data.heroes_33.h00051',
    'common_data.heroes_33.h00052',
    'common_data.heroes_33.h00053',
    'common_data.heroes_33.h00054',
    'common_data.heroes_33.h00055',
    'common_data.heroes_33.h00056',
    'common_data.heroes_33.h00057',
    'common_data.heroes_33.h00058',
    'common_data.heroes_33.h00059',
    'common_data.heroes_33.h00060',
    'common_data.heroes_33.h00061',
    'common_data.heroes_33.h00062',
    'common_data.heroes_33.h00063',
    'common_data.heroes_33.h00064',
    'common_data.heroes_33.h00065',
    'common_data.heroes_33.h00066',
    'common_data.heroes_33.h00067',
    'common_data.heroes_33.h00068',
    'common_data.heroes_33.h00069',
    'common_data.heroes_33.h00070',
    'common_data.heroes_33.h00071',
    'common_data.heroes_33.h00072',
    'common_data.heroes_33.h00073',
    'common_data.heroes_33.h00074',
    'common_data.heroes_33.h00075',
    'common_data.heroes_33.h00076',
    'common_data.heroes_33.h00077',
    'common_data.heroes_33.h00078',
    'common_data.heroes_33.h00079',
    'common_data.heroes_33.h00080',
    'common_data.heroes_33.h00081',
    'common_data.heroes_33.h00082',
    'common_data.heroes_33.h00083',
    'common_data.heroes_33.h00084',
    'common_data.heroes_33.h00085',
    'common_data.heroes_33.h00086',
    'common_data.heroes_33.h00087',
    'common_data.heroes_33.h00091',
    'common_data.heroes_33.h00092',
    'common_data.heroes_33.h00093',
    'common_data.heroes_33.h00094',
    'common_data.heroes_33.h00095',
    'common_data.heroes_33.h00096',
    'common_data.heroes_33.h00097',
    'common_data.heroes_33.h00098',
    'common_data.heroes_33.h00099',
    'common_data.heroes_33.h00100',
    'common_data.heroes_33.h00101',
    'common_data.heroes_33.h00102',
    'common_data.heroes_33.h00103',
    'common_data.heroes_33.h00104',
    'common_data.heroes_33.h00105',
    'common_data.heroes_33.h00106',
    'common_data.heroes_33.h00107',
    'common_data.heroes_33.h00108',
    'common_data.heroes_33.h00109',
    'common_data.heroes_33.h00110',
    'common_data.heroes_33.h00112',
    'common_data.heroes_33.h00113',
    'common_data.heroes_33.h00114',
    'common_data.heroes_33.h00115',
    'common_data.heroes_33.h00116',
    'common_data.heroes_33.h00117',
    'common_data.heroes_33.h00119',
    'common_data.heroes_33.h00122',
    'common_data.heroes_33.h00124',
    'common_data.heroes_33.h00125',
    'common_data.heroes_33.h00127',
    'common_data.heroes_33.h00128',
    'common_data.heroes_33.h00129',
    'common_data.heroes_33.h00130',
    'common_data.heroes_33.h00131',
    'common_data.heroes_33.h00132',
    'common_data.heroes_33.h00133',
    'common_data.heroes_33.h00134',
    'common_data.heroes_33.h00135',
    'common_data.heroes_33.h00136',
    'common_data.heroes_33.h00139',
    'common_data.heroes_33.h00195',
    'common_data.heroes_33.h00500',
    'common_data.heroes_33.h00630',
    'common_data.heroes_33.h01001',
    'common_data.heroes_33.h01301',
    'common_data.heroes_33.h01302',
    'common_data.heroes_33.h01303',
    'common_data.heroes_33.h01601',
    'common_data.heroes_33.h01602',
    'common_data.heroes_33.h02501',
    'common_data.heroes_33.h02902',
    'common_data.heroes_33.h05101',
    'common_data.heroes_33.h05501',
    'common_data.heroes_33.h06001',
    'common_data.heroes_33.h06002',
    'common_data.heroes_33.h06101',
    'common_data.heroes_33.h06401',
    'common_data.heroes_33.h06901',
    'common_data.heroes_33.h07901',
    'common_data.heroes_33.h08201',
    'common_data.heroes_33.h08202',
    'common_data.heroes_33.h09801',
    'common_data.heroes_33.h09802',
    'common_data.heroes_33.h09901',
    'common_data.heroes_33.h100001',
    'common_data.heroes_33.h100002',
    'common_data.heroes_33.h100003',
    'common_data.heroes_33.h100004',
    'common_data.heroes_33.h100005',
    'common_data.heroes_33.h100006',
    'common_data.heroes_33.h100007',
    'common_data.heroes_33.h100008',
    'common_data.heroes_33.h100009',
    'common_data.heroes_33.h10001',
    'common_data.heroes_33.h10002',
    'common_data.heroes_33.h10003',
    'common_data.heroes_33.h10004',
    'common_data.heroes_33.h10005',
    'common_data.heroes_33.h10006',
    'common_data.heroes_33.h10007',
    'common_data.heroes_33.h10008',
    'common_data.heroes_33.h10010',
    'common_data.heroes_33.h10020',
    'common_data.heroes_33.h10023',
    'common_data.heroes_33.h10025',
    'common_data.heroes_33.h10027',
    'common_data.heroes_33.h10040',
    'common_data.heroes_33.h10044',
    'common_data.heroes_33.h10046',
    'common_data.heroes_33.h10078',
    'common_data.heroes_33.h10098',
    'common_data.heroes_33.h10101',
    'common_data.heroes_33.h10102',
    'common_data.heroes_33.h10103',
    'common_data.heroes_33.h10104',
    'common_data.heroes_33.h10105',
    'common_data.heroes_33.h10106',
    'common_data.heroes_33.h10107',
    'common_data.heroes_33.h10108',
    'common_data.heroes_33.h10109',
    'common_data.heroes_33.h10110',
    'common_data.heroes_33.h10116',
    'common_data.heroes_33.h10201',
    'common_data.heroes_33.h10212',
    'common_data.heroes_33.h10214',
    'common_data.heroes_33.h10215',
    'common_data.heroes_33.h10219',
    'common_data.heroes_33.h10221',
    'common_data.heroes_33.h10237',
    'common_data.heroes_33.h10242',
    'common_data.heroes_33.h10251',
    'common_data.heroes_33.h10271',
    'common_data.heroes_33.h10276',
    'common_data.heroes_33.h11001',
    'common_data.heroes_33.h11002',
    'common_data.heroes_33.h11003',
    'common_data.heroes_33.h11004',
    'common_data.heroes_33.h11005',
    'common_data.heroes_33.h11006',
    'common_data.heroes_33.h11007',
    'common_data.heroes_33.h11008',
    'common_data.heroes_33.h11009',
    'common_data.heroes_33.h11010',
    'common_data.heroes_33.h11011',
    'common_data.heroes_33.h11012',
    'common_data.heroes_33.h11013',
    'common_data.heroes_33.h11014',
    'common_data.heroes_33.h11016',
    'common_data.heroes_33.h11017',
    'common_data.heroes_33.h11107',
    'common_data.heroes_33.h11108',
    'common_data.heroes_33.h11109',
    'common_data.heroes_33.h11110',
    'common_data.heroes_33.h11111',
    'common_data.heroes_33.h11112',
    'common_data.heroes_33.h11113',
    'common_data.heroes_33.h11114',
    'common_data.heroes_33.h11115',
    'common_data.heroes_33.h11116',
    'common_data.heroes_33.h11118',
    'common_data.heroes_33.h11201',
    'common_data.heroes_33.h11202',
    'common_data.heroes_33.h11203',
    'common_data.heroes_33.h11204',
    'common_data.heroes_33.h11205',
    'common_data.heroes_33.h11206',
    'common_data.heroes_33.h11207',
    'common_data.heroes_33.h11210',
    'common_data.heroes_33.h11211',
    'common_data.heroes_33.h11212',
    'common_data.heroes_33.h11214',
    'common_data.heroes_33.h11216',
    'common_data.heroes_33.h11217',
    'common_data.heroes_33.h11401',
    'common_data.heroes_33.h11402',
    'common_data.heroes_33.h11403',
    'common_data.heroes_33.h11404',
    'common_data.heroes_33.h115001',
    'common_data.heroes_33.h13301',
    'common_data.heroes_33.h19999',
    'common_data.heroes_33.h20001',
    'common_data.heroes_33.h20002',
    'common_data.heroes_33.h20003',
    'common_data.heroes_33.h20004',
    'common_data.heroes_33.h20005',
    'common_data.heroes_33.h20006',
    'common_data.heroes_33.h20007',
    'common_data.heroes_33.h20008',
    'common_data.heroes_33.h20009',
    'common_data.heroes_33.h21003',
    'common_data.heroes_33.h22003',
    'common_data.heroes_33.h30001',
    'common_data.heroes_33.h30002',
    'common_data.heroes_33.h31000',
    'common_data.heroes_33.h31001',
    'common_data.heroes_33.h31002',
    'common_data.heroes_33.h31003',
    'common_data.heroes_33.h31004',
    'common_data.heroes_33.h32000',
    'common_data.heroes_33.h32001',
    'common_data.heroes_33.h32002',
    'common_data.heroes_33.h32003',
    'common_data.heroes_33.h33000',
    'common_data.heroes_33.h33001',
    'common_data.heroes_33.h33002',
    'common_data.heroes_33.h34000',
    'common_data.heroes_33.h34001',
    'common_data.heroes_33.h34002',
    'common_data.heroes_33.h34003',
    'common_data.heroes_33.h34010',
    'common_data.heroes_33.h34011',
    'common_data.heroes_33.h34012',
    'common_data.heroes_33.h34013',
    'common_data.heroes_33.h34020',
    'common_data.heroes_33.h34021',
    'common_data.heroes_33.h34022',
    'common_data.heroes_33.h34023',
    'common_data.heroes_33.h34100',
    'common_data.heroes_33.h34101',
    'common_data.heroes_33.h34200',
    'common_data.heroes_33.h34201',
    'common_data.heroes_33.h34202',
    'common_data.heroes_33.h35000',
    'common_data.heroes_33.h35001',
    'common_data.heroes_33.h35002',
    'common_data.heroes_33.h35003',
    'common_data.heroes_33.h35010',
    'common_data.heroes_33.h35011',
    'common_data.heroes_33.h35012',
    'common_data.heroes_33.h35013',
    'common_data.heroes_33.h35066',
    'common_data.heroes_33.h35100',
    'common_data.heroes_33.h35101',
    'common_data.heroes_33.h36000',
    'common_data.heroes_33.h36003',
    'common_data.heroes_33.h37000',
    'common_data.heroes_33.h37003',
    'common_data.heroes_33.h38000',
    'common_data.heroes_33.h38003',
    'common_data.heroes_33.h39000',
    'common_data.heroes_33.h39003',
    'common_data.heroes_33.h40000',
    'common_data.heroes_33.h41001',
    'common_data.heroes_33.h560001',
    'common_data.heroes_33.h560002',
    'common_data.heroes_33.h70001',
    'common_data.heroes_33.h70002',
    'common_data.heroes_33.h70003',
    'common_data.heroes_33.h90002',
    'common_data.heroes_33.h90004',
    'common_data.heroes_33.h90026',
    'common_data.heroes_33.h90040',
    'common_data.heroes_fire.h00000',
    'common_data.heroes_fire.h00008',
    'common_data.heroes_fire.h00018',
    'common_data.heroes_fire.h00031',
    'common_data.heroes_fire.h00043',
    'common_data.heroes_fire.h00049',
    'common_data.heroes_fire.h00056',
    'common_data.heroes_fire.h00058',
    'common_data.heroes_fire.h00064',
    'common_data.heroes_fire.h00065',
    'common_data.heroes_fire.h00067',
    'common_data.heroes_fire.h00070',
    'common_data.heroes_fire.h00073',
    'common_data.heroes_fire.h00077',
    'common_data.heroes_fire.h00078',
    'common_data.heroes_fire.h00092',
    'common_data.heroes_fire.h00099',
    'common_data.heroes_fire.h00101',
    'common_data.heroes_fire.h00104',
    'common_data.heroes_fire.h00105',
    'common_data.heroes_imba.h00000',
    'common_data.heroes_imba.h00001',
    'common_data.heroes_imba.h00002',
    'common_data.heroes_imba.h00003',
    'common_data.heroes_imba.h00004',
    'common_data.heroes_imba.h00005',
    'common_data.heroes_imba.h00006',
    'common_data.heroes_imba.h00007',
    'common_data.heroes_imba.h00008',
    'common_data.heroes_imba.h00009',
    'common_data.heroes_imba.h00010',
    'common_data.heroes_imba.h00011',
    'common_data.heroes_imba.h00012',
    'common_data.heroes_imba.h00013',
    'common_data.heroes_imba.h00014',
    'common_data.heroes_imba.h00015',
    'common_data.heroes_imba.h00016',
    'common_data.heroes_imba.h00017',
    'common_data.heroes_imba.h00018',
    'common_data.heroes_imba.h00019',
    'common_data.heroes_imba.h00020',
    'common_data.heroes_imba.h00021',
    'common_data.heroes_imba.h00022',
    'common_data.heroes_imba.h00023',
    'common_data.heroes_imba.h00024',
    'common_data.heroes_imba.h00025',
    'common_data.heroes_imba.h00026',
    'common_data.heroes_imba.h00027',
    'common_data.heroes_imba.h00028',
    'common_data.heroes_imba.h00029',
    'common_data.heroes_imba.h00030',
    'common_data.heroes_imba.h00031',
    'common_data.heroes_imba.h00032',
    'common_data.heroes_imba.h00033',
    'common_data.heroes_imba.h00034',
    'common_data.heroes_imba.h00035',
    'common_data.heroes_imba.h00036',
    'common_data.heroes_imba.h00037',
    'common_data.heroes_imba.h00038',
    'common_data.heroes_imba.h00039',
    'common_data.heroes_imba.h00040',
    'common_data.heroes_imba.h00041',
    'common_data.heroes_imba.h00042',
    'common_data.heroes_imba.h00043',
    'common_data.heroes_imba.h00044',
    'common_data.heroes_imba.h00045',
    'common_data.heroes_imba.h00046',
    'common_data.heroes_imba.h00047',
    'common_data.heroes_imba.h00048',
    'common_data.heroes_imba.h00049',
    'common_data.heroes_imba.h00050',
    'common_data.heroes_imba.h00051',
    'common_data.heroes_imba.h00052',
    'common_data.heroes_imba.h00053',
    'common_data.heroes_imba.h00054',
    'common_data.heroes_imba.h00055',
    'common_data.heroes_imba.h00056',
    'common_data.heroes_imba.h00057',
    'common_data.heroes_imba.h00058',
    'common_data.heroes_imba.h00059',
    'common_data.heroes_imba.h00060',
    'common_data.heroes_imba.h00061',
    'common_data.heroes_imba.h00062',
    'common_data.heroes_imba.h00063',
    'common_data.heroes_imba.h00064',
    'common_data.heroes_imba.h00065',
    'common_data.heroes_imba.h00066',
    'common_data.heroes_imba.h00067',
    'common_data.heroes_imba.h00068',
    'common_data.heroes_imba.h00069',
    'common_data.heroes_imba.h00070',
    'common_data.heroes_imba.h00071',
    'common_data.heroes_imba.h00072',
    'common_data.heroes_imba.h00073',
    'common_data.heroes_imba.h00074',
    'common_data.heroes_imba.h00075',
    'common_data.heroes_imba.h00076',
    'common_data.heroes_imba.h00077',
    'common_data.heroes_imba.h00078',
    'common_data.heroes_imba.h00079',
    'common_data.heroes_imba.h00080',
    'common_data.heroes_imba.h00081',
    'common_data.heroes_imba.h00083',
    'common_data.heroes_imba.h00084',
    'common_data.heroes_imba.h00085',
    'common_data.heroes_imba.h00086',
    'common_data.heroes_imba.h00087',
    'common_data.heroes_imba.h00091',
    'common_data.heroes_imba.h00092',
    'common_data.heroes_imba.h00093',
    'common_data.heroes_imba.h00094',
    'common_data.heroes_imba.h00095',
    'common_data.heroes_imba.h00096',
    'common_data.heroes_imba.h00097',
    'common_data.heroes_imba.h00098',
    'common_data.heroes_imba.h00099',
    'common_data.heroes_imba.h00100',
    'common_data.heroes_imba.h00103',
    'common_data.heroes_imba.h00104',
    'common_data.heroes_imba.h00195',
    'common_data.heroes_imba.h01001',
    'common_data.heroes_imba.h01301',
    'common_data.heroes_imba.h01302',
    'common_data.heroes_imba.h01303',
    'common_data.heroes_imba.h01601',
    'common_data.heroes_imba.h01602',
    'common_data.heroes_imba.h02501',
    'common_data.heroes_imba.h02902',
    'common_data.heroes_imba.h05101',
    'common_data.heroes_imba.h05501',
    'common_data.heroes_imba.h06001',
    'common_data.heroes_imba.h06002',
    'common_data.heroes_imba.h06101',
    'common_data.heroes_imba.h06401',
    'common_data.heroes_imba.h06901',
    'common_data.heroes_imba.h09801',
    'common_data.heroes_imba.h09802',
    'common_data.heroes_imba.h09901',
    'common_data.heroes_imba.h10001',
    'common_data.heroes_imba.h10002',
    'common_data.heroes_imba.h10003',
    'common_data.heroes_imba.h10004',
    'common_data.heroes_imba.h10005',
    'common_data.heroes_imba.h10006',
    'common_data.heroes_imba.h10007',
    'common_data.heroes_imba.h10008',
    'common_data.heroes_imba.h10010',
    'common_data.heroes_imba.h10020',
    'common_data.heroes_imba.h10023',
    'common_data.heroes_imba.h10025',
    'common_data.heroes_imba.h10027',
    'common_data.heroes_imba.h10040',
    'common_data.heroes_imba.h10044',
    'common_data.heroes_imba.h10046',
    'common_data.heroes_imba.h10078',
    'common_data.heroes_imba.h10098',
    'common_data.heroes_imba.h10101',
    'common_data.heroes_imba.h10102',
    'common_data.heroes_imba.h10103',
    'common_data.heroes_imba.h10104',
    'common_data.heroes_imba.h10105',
    'common_data.heroes_imba.h10106',
    'common_data.heroes_imba.h10107',
    'common_data.heroes_imba.h10108',
    'common_data.heroes_imba.h10109',
    'common_data.heroes_imba.h10110',
    'common_data.heroes_imba.h10116',
    'common_data.heroes_imba.h10201',
    'common_data.heroes_imba.h10212',
    'common_data.heroes_imba.h10214',
    'common_data.heroes_imba.h10215',
    'common_data.heroes_imba.h10219',
    'common_data.heroes_imba.h10221',
    'common_data.heroes_imba.h10237',
    'common_data.heroes_imba.h10242',
    'common_data.heroes_imba.h10251',
    'common_data.heroes_imba.h10271',
    'common_data.heroes_imba.h10276',
    'common_data.heroes_imba.h11001',
    'common_data.heroes_imba.h11002',
    'common_data.heroes_imba.h11003',
    'common_data.heroes_imba.h11004',
    'common_data.heroes_imba.h11005',
    'common_data.heroes_imba.h11006',
    'common_data.heroes_imba.h11007',
    'common_data.heroes_imba.h11008',
    'common_data.heroes_imba.h11009',
    'common_data.heroes_imba.h11010',
    'common_data.heroes_imba.h11011',
    'common_data.heroes_imba.h11012',
    'common_data.heroes_imba.h11013',
    'common_data.heroes_imba.h11014',
    'common_data.heroes_imba.h11016',
    'common_data.heroes_imba.h11017',
    'common_data.heroes_imba.h11107',
    'common_data.heroes_imba.h11108',
    'common_data.heroes_imba.h11109',
    'common_data.heroes_imba.h11110',
    'common_data.heroes_imba.h11111',
    'common_data.heroes_imba.h11112',
    'common_data.heroes_imba.h11113',
    'common_data.heroes_imba.h11114',
    'common_data.heroes_imba.h11115',
    'common_data.heroes_imba.h11116',
    'common_data.heroes_imba.h11118',
    'common_data.heroes_imba.h19999',
    'common_data.heroes_imba.h20001',
    'common_data.heroes_imba.h20002',
    'common_data.heroes_imba.h20003',
    'common_data.heroes_imba.h20004',
    'common_data.heroes_imba.h20005',
    'common_data.heroes_imba.h20006',
    'common_data.heroes_imba.h20007',
    'common_data.heroes_imba.h20008',
    'common_data.heroes_imba.h20009',
    'common_data.heroes_imba.h21003',
    'common_data.heroes_imba.h22003',
    'common_data.heroes_imba.h30001',
    'common_data.heroes_imba.h30002',
    'common_data.heroes_imba.h31000',
    'common_data.heroes_imba.h31001',
    'common_data.heroes_imba.h31002',
    'common_data.heroes_imba.h31003',
    'common_data.heroes_imba.h31004',
    'common_data.heroes_imba.h32000',
    'common_data.heroes_imba.h32001',
    'common_data.heroes_imba.h32002',
    'common_data.heroes_imba.h32003',
    'common_data.heroes_imba.h33000',
    'common_data.heroes_imba.h33001',
    'common_data.heroes_imba.h33002',
    'common_data.heroes_imba.h34000',
    'common_data.heroes_imba.h34001',
    'common_data.heroes_imba.h34002',
    'common_data.heroes_imba.h34003',
    'common_data.heroes_imba.h34010',
    'common_data.heroes_imba.h34011',
    'common_data.heroes_imba.h34012',
    'common_data.heroes_imba.h34013',
    'common_data.heroes_imba.h34100',
    'common_data.heroes_imba.h34101',
    'common_data.heroes_imba.h35000',
    'common_data.heroes_imba.h35001',
    'common_data.heroes_imba.h35002',
    'common_data.heroes_imba.h35003',
    'common_data.heroes_imba.h35010',
    'common_data.heroes_imba.h35011',
    'common_data.heroes_imba.h35012',
    'common_data.heroes_imba.h35013',
    'common_data.heroes_imba.h35100',
    'common_data.heroes_imba.h35101',
    'common_data.heroes_imba.h36000',
    'common_data.heroes_imba.h36003',
    'common_data.heroes_imba.h37000',
    'common_data.heroes_imba.h37003',
    'common_data.heroes_imba.h38000',
    'common_data.heroes_imba.h38003',
    'common_data.heroes_imba.h39000',
    'common_data.heroes_imba.h39003',
    'common_data.heroes_imba.h40000',
    'common_data.heroes_imba.h70001',
    'common_data.heroes_imba.h70002',
    'common_data.heroes_imba.h70003',
    'common_data.heroes_imba.h90002',
    'common_data.heroes_imba.h90004',
    'common_data.heroes_imba.h90026',
    'common_data.heroes_imba.h90040',
    'common_data.heros.h00000',
    'common_data.heros.h00001',
    'common_data.heros.h00002',
    'common_data.heros.h00003',
    'common_data.heros.h00004',
    'common_data.heros.h00005',
    'common_data.heros.h00006',
    'common_data.heros.h00007',
    'common_data.heros.h00008',
    'common_data.heros.h00009',
    'common_data.heros.h00010',
    'common_data.heros.h00011',
    'common_data.heros.h00012',
    'common_data.heros.h00013',
    'common_data.heros.h00014',
    'common_data.heros.h00015',
    'common_data.heros.h00016',
    'common_data.heros.h00017',
    'common_data.heros.h00018',
    'common_data.heros.h00019',
    'common_data.heros.h00020',
    'common_data.heros.h00021',
    'common_data.heros.h00022',
    'common_data.heros.h00023',
    'common_data.heros.h00024',
    'common_data.heros.h00025',
    'common_data.heros.h00026',
    'common_data.heros.h00027',
    'common_data.heros.h00028',
    'common_data.heros.h00029',
    'common_data.heros.h00030',
    'common_data.heros.h00031',
    'common_data.heros.h00032',
    'common_data.heros.h00033',
    'common_data.heros.h00034',
    'common_data.heros.h00035',
    'common_data.heros.h00036',
    'common_data.heros.h00037',
    'common_data.heros.h00038',
    'common_data.heros.h00039',
    'common_data.heros.h00040',
    'common_data.heros.h00041',
    'common_data.heros.h00042',
    'common_data.heros.h00043',
    'common_data.heros.h00044',
    'common_data.heros.h00045',
    'common_data.heros.h00046',
    'common_data.heros.h00047',
    'common_data.heros.h00048',
    'common_data.heros.h00049',
    'common_data.heros.h00050',
    'common_data.heros.h00051',
    'common_data.heros.h00052',
    'common_data.heros.h00053',
    'common_data.heros.h00054',
    'common_data.heros.h00055',
    'common_data.heros.h00056',
    'common_data.heros.h00057',
    'common_data.heros.h00058',
    'common_data.heros.h00059',
    'common_data.heros.h00060',
    'common_data.heros.h00061',
    'common_data.heros.h00062',
    'common_data.heros.h00063',
    'common_data.heros.h00064',
    'common_data.heros.h00065',
    'common_data.heros.h00066',
    'common_data.heros.h00067',
    'common_data.heros.h00068',
    'common_data.heros.h00069',
    'common_data.heros.h00070',
    'common_data.heros.h00071',
    'common_data.heros.h00072',
    'common_data.heros.h00073',
    'common_data.heros.h00074',
    'common_data.heros.h00075',
    'common_data.heros.h00076',
    'common_data.heros.h00077',
    'common_data.heros.h00078',
    'common_data.heros.h00079',
    'common_data.heros.h00080',
    'common_data.heros.h00081',
    'common_data.heros.h00082',
    'common_data.heros.h00083',
    'common_data.heros.h00084',
    'common_data.heros.h00085',
    'common_data.heros.h00086',
    'common_data.heros.h00087',
    'common_data.heros.h00091',
    'common_data.heros.h00092',
    'common_data.heros.h00093',
    'common_data.heros.h00094',
    'common_data.heros.h00095',
    'common_data.heros.h00096',
    'common_data.heros.h00097',
    'common_data.heros.h00098',
    'common_data.heros.h00099',
    'common_data.heros.h00100',
    'common_data.heros.h00101',
    'common_data.heros.h00102',
    'common_data.heros.h00103',
    'common_data.heros.h00104',
    'common_data.heros.h00105',
    'common_data.heros.h00106',
    'common_data.heros.h00107',
    'common_data.heros.h00108',
    'common_data.heros.h00109',
    'common_data.heros.h00110',
    'common_data.heros.h00112',
    'common_data.heros.h00113',
    'common_data.heros.h00114',
    'common_data.heros.h00115',
    'common_data.heros.h00116',
    'common_data.heros.h00117',
    'common_data.heros.h00119',
    'common_data.heros.h00122',
    'common_data.heros.h00124',
    'common_data.heros.h00125',
    'common_data.heros.h00127',
    'common_data.heros.h00128',
    'common_data.heros.h00129',
    'common_data.heros.h00130',
    'common_data.heros.h00131',
    'common_data.heros.h00132',
    'common_data.heros.h00133',
    'common_data.heros.h00134',
    'common_data.heros.h00135',
    'common_data.heros.h00136',
    'common_data.heros.h00139',
    'common_data.heros.h00140',
    'common_data.heros.h00141',
    'common_data.heros.h00142',
    'common_data.heros.h00143',
    'common_data.heros.h00144',
    'common_data.heros.h00145',
    'common_data.heros.h00146',
    'common_data.heros.h00147',
    'common_data.heros.h00148',
    'common_data.heros.h00149',
    'common_data.heros.h00150',
    'common_data.heros.h00151',
    'common_data.heros.h00152',
    'common_data.heros.h00195',
    'common_data.heros.h00241',
    'common_data.heros.h00242',
    'common_data.heros.h00500',
    'common_data.heros.h00630',
    'common_data.heros.h01001',
    'common_data.heros.h01301',
    'common_data.heros.h01302',
    'common_data.heros.h01303',
    'common_data.heros.h01601',
    'common_data.heros.h01602',
    'common_data.heros.h02501',
    'common_data.heros.h02902',
    'common_data.heros.h05101',
    'common_data.heros.h05501',
    'common_data.heros.h06001',
    'common_data.heros.h06002',
    'common_data.heros.h06101',
    'common_data.heros.h06401',
    'common_data.heros.h06901',
    'common_data.heros.h08201',
    'common_data.heros.h08202',
    'common_data.heros.h09801',
    'common_data.heros.h09802',
    'common_data.heros.h09901',
    'common_data.heros.h100001',
    'common_data.heros.h100002',
    'common_data.heros.h100003',
    'common_data.heros.h100004',
    'common_data.heros.h100005',
    'common_data.heros.h100006',
    'common_data.heros.h100007',
    'common_data.heros.h100008',
    'common_data.heros.h100009',
    'common_data.heros.h10001',
    'common_data.heros.h10002',
    'common_data.heros.h10003',
    'common_data.heros.h10004',
    'common_data.heros.h10005',
    'common_data.heros.h10006',
    'common_data.heros.h10007',
    'common_data.heros.h10008',
    'common_data.heros.h10010',
    'common_data.heros.h10020',
    'common_data.heros.h10023',
    'common_data.heros.h10025',
    'common_data.heros.h10027',
    'common_data.heros.h10040',
    'common_data.heros.h10044',
    'common_data.heros.h10046',
    'common_data.heros.h10078',
    'common_data.heros.h10098',
    'common_data.heros.h10101',
    'common_data.heros.h10102',
    'common_data.heros.h10103',
    'common_data.heros.h10104',
    'common_data.heros.h10105',
    'common_data.heros.h10106',
    'common_data.heros.h10107',
    'common_data.heros.h10108',
    'common_data.heros.h10109',
    'common_data.heros.h10110',
    'common_data.heros.h10116',
    'common_data.heros.h10201',
    'common_data.heros.h10212',
    'common_data.heros.h10214',
    'common_data.heros.h10215',
    'common_data.heros.h10219',
    'common_data.heros.h10221',
    'common_data.heros.h10237',
    'common_data.heros.h10242',
    'common_data.heros.h10251',
    'common_data.heros.h10271',
    'common_data.heros.h10276',
    'common_data.heros.h11001',
    'common_data.heros.h11002',
    'common_data.heros.h11003',
    'common_data.heros.h11004',
    'common_data.heros.h11005',
    'common_data.heros.h11006',
    'common_data.heros.h11007',
    'common_data.heros.h11008',
    'common_data.heros.h11009',
    'common_data.heros.h11010',
    'common_data.heros.h11011',
    'common_data.heros.h11012',
    'common_data.heros.h11013',
    'common_data.heros.h11014',
    'common_data.heros.h11016',
    'common_data.heros.h11017',
    'common_data.heros.h11107',
    'common_data.heros.h11108',
    'common_data.heros.h11109',
    'common_data.heros.h11110',
    'common_data.heros.h11111',
    'common_data.heros.h11112',
    'common_data.heros.h11113',
    'common_data.heros.h11114',
    'common_data.heros.h11115',
    'common_data.heros.h11116',
    'common_data.heros.h11118',
    'common_data.heros.h11120',
    'common_data.heros.h11121',
    'common_data.heros.h11201',
    'common_data.heros.h11202',
    'common_data.heros.h11203',
    'common_data.heros.h11204',
    'common_data.heros.h11205',
    'common_data.heros.h11206',
    'common_data.heros.h11207',
    'common_data.heros.h11210',
    'common_data.heros.h11211',
    'common_data.heros.h11212',
    'common_data.heros.h11214',
    'common_data.heros.h11216',
    'common_data.heros.h11217',
    'common_data.heros.h11401',
    'common_data.heros.h11402',
    'common_data.heros.h11403',
    'common_data.heros.h11404',
    'common_data.heros.h115001',
    'common_data.heros.h13301',
    'common_data.heros.h19999',
    'common_data.heros.h20001',
    'common_data.heros.h20002',
    'common_data.heros.h20003',
    'common_data.heros.h20004',
    'common_data.heros.h20005',
    'common_data.heros.h20006',
    'common_data.heros.h20007',
    'common_data.heros.h20008',
    'common_data.heros.h20009',
    'common_data.heros.h21003',
    'common_data.heros.h22003',
    'common_data.heros.h30001',
    'common_data.heros.h30002',
    'common_data.heros.h31000',
    'common_data.heros.h31001',
    'common_data.heros.h31002',
    'common_data.heros.h31003',
    'common_data.heros.h31004',
    'common_data.heros.h32000',
    'common_data.heros.h32001',
    'common_data.heros.h32002',
    'common_data.heros.h32003',
    'common_data.heros.h33000',
    'common_data.heros.h33001',
    'common_data.heros.h33002',
    'common_data.heros.h34000',
    'common_data.heros.h34001',
    'common_data.heros.h34002',
    'common_data.heros.h34003',
    'common_data.heros.h34010',
    'common_data.heros.h34011',
    'common_data.heros.h34012',
    'common_data.heros.h34013',
    'common_data.heros.h34020',
    'common_data.heros.h34021',
    'common_data.heros.h34022',
    'common_data.heros.h34023',
    'common_data.heros.h34100',
    'common_data.heros.h34101',
    'common_data.heros.h34200',
    'common_data.heros.h34201',
    'common_data.heros.h34202',
    'common_data.heros.h35000',
    'common_data.heros.h35001',
    'common_data.heros.h35002',
    'common_data.heros.h35003',
    'common_data.heros.h35010',
    'common_data.heros.h35011',
    'common_data.heros.h35012',
    'common_data.heros.h35013',
    'common_data.heros.h35066',
    'common_data.heros.h35100',
    'common_data.heros.h35101',
    'common_data.heros.h36000',
    'common_data.heros.h36003',
    'common_data.heros.h37000',
    'common_data.heros.h37003',
    'common_data.heros.h38000',
    'common_data.heros.h38003',
    'common_data.heros.h39000',
    'common_data.heros.h39003',
    'common_data.heros.h39004',
    'common_data.heros.h40000',
    'common_data.heros.h560001',
    'common_data.heros.h560002',
    'common_data.heros.h70001',
    'common_data.heros.h70002',
    'common_data.heros.h70003',
    'common_data.heros.h90002',
    'common_data.heros.h90004',
    'common_data.heros.h90026',
    'common_data.heros.h90040',
    'common_data.high_frame_rate_model_data',
    'common_data.high_pop_live_random_drop_gift_data',
    'common_data.high_pop_live_send_gift_reward_data',
    'common_data.hit_box.h00000',
    'common_data.hit_box.h01020',
    'common_data.hit_box.h01024',
    'common_data.hit_box.h01029',
    'common_data.hit_box.h01036',
    'common_data.hit_box.h01038',
    'common_data.hit_box.h01039',
    'common_data.hit_box.h01040',
    'common_data.hit_box.h01042',
    'common_data.hit_box.h01043',
    'common_data.home_bgm_item_data',
    'common_data.home_builder_cheer_data',
    'common_data.home_match_mode_data',
    'common_data.home_match_mode_new_data',
    'common_data.home_match_mode_new_data_h52',
    'common_data.home_match_mode_new_data_h52ea',
    'common_data.home_match_mode_new_data_h52hmt',
    'common_data.home_match_mode_new_data_h52naxx2gb',
    'common_data.hook_param_data',
    'common_data.hundred_day_activity_word_data',
    'common_data.intimacy_affect_shadow_score_data',
    'common_data.item_money_data',
    'common_data.item_price_data',
    'common_data.japanese_term_translation_data',
    'common_data.jigsaw_nationday_reward_data',
    'common_data.joker.j00001',
    'common_data.joker.j00002',
    'common_data.joker.j00005',
    'common_data.joker.j00007',
    'common_data.joker.j00009',
    'common_data.joker.j00018',
    'common_data.joker.j00021',
    'common_data.joker.j00024',
    'common_data.joker.j00025',
    'common_data.joker.j00026',
    'common_data.joker.j00027',
    'common_data.joker.j00115',
    'common_data.joker.j00116',
    'common_data.joker.j00117',
    'common_data.joker.j00120',
    'common_data.joker.j00122',
    'common_data.joker.j00128',
    'common_data.joker.j00134',
    'common_data.joker.j00135',
    'common_data.joker.j00145',
    'common_data.joker.j00146',
    'common_data.joker.j00149',
    'common_data.joker.j00151',
    'common_data.joker.j00152',
    'common_data.joker.j00153',
    'common_data.joker.j00155',
    'common_data.joker.j00156',
    'common_data.joker.j00157',
    'common_data.joker.j00159',
    'common_data.joker.j00160',
    'common_data.joker.j00161',
    'common_data.joker.j00162',
    'common_data.joker.j00165',
    'common_data.joker.j00166',
    'common_data.joker.j00167',
    'common_data.joker.j00168',
    'common_data.joker.j00169',
    'common_data.joker.j00170',
    'common_data.joker.j00171',
    'common_data.joker.j00172',
    'common_data.joker.j00173',
    'common_data.joker.j00174',
    'common_data.joker.j00175',
    'common_data.joker.j00453',
    'common_data.joker.j10002',
    'common_data.joker.j10006',
    'common_data.joker.j10010',
    'common_data.joker.j10014',
    'common_data.joker.j10026',
    'common_data.joker.j10027',
    'common_data.joker.j10036',
    'common_data.joker.j12001',
    'common_data.joker.j13001',
    'common_data.joker.j19001',
    'common_data.joker.j19002',
    'common_data.joker.j20001',
    'common_data.joker_card_category_data',
    'common_data.joker_card_data',
    'common_data.joker_card_data_S1',
    'common_data.joker_card_data_S2',
    'common_data.joker_card_func_data',
    'common_data.joker_card_quality_data',
    'common_data.joker_category_data',
    'common_data.joker_category_desc_data',
    'common_data.joker_event_func_data',
    'common_data.joker_p_c_act_data',
    'common_data.joker_p_c_act_data_S1',
    'common_data.joker_p_c_cond_data',
    'common_data.joker_p_c_cond_data_S1',
    'common_data.joker_p_c_cond_data_S2',
    'common_data.joker_p_c_func_data',
    'common_data.joker_p_c_func_data_S1',
    'common_data.joker_p_c_func_data_S100',
    'common_data.joker_p_c_func_data_S2',
    'common_data.joker_prop_data',
    'common_data.joker_sticker_data',
    'common_data.jungle_line_gold_punish_data',
    'common_data.kda_affect_elo_data',
    'common_data.keep_watch_target_area_param_data',
    'common_data.keep_watch_target_around_param_data',
    'common_data.keep_watch_target_hp_param_data',
    'common_data.key_skill_data',
    'common_data.kill_sfx_item_base_data',
    'common_data.kill_sfx_item_data',
    'common_data.kill_stat_data',
    'common_data.kill_tip_item_base_data',
    'common_data.kill_tip_item_data',
    'common_data.kol_zone_data',
    'common_data.lbs_code_data',
    'common_data.lbs_hero_rank_data',
    'common_data.letter_type_data',
    'common_data.level_rank_season_time_data',
    'common_data.level_reward_data',
    'common_data.lianliankan_config_data',
    'common_data.link_infinite_lottery_data',
    'common_data.location_info_base_data',
    'common_data.log_desc_data',
    'common_data.log_expire_data',
    'common_data.log_field_data',
    'common_data.log_index_data',
    'common_data.login_data',
    'common_data.login_white_list_data',
    'common_data.lose_days_affect_shadow_score_data',
    'common_data.lost_ai_assist_data',
    'common_data.love_star_const_data',
    'common_data.lovestar_thanks_voice_data',
    'common_data.lucky_action_data',
    'common_data.lucky_hero_data',
    'common_data.lucky_mode_data',
    'common_data.lucky_sign_reward_data',
    'common_data.lucky_turntable_exchange_data',
    'common_data.lucky_wheel_reward_data',
    'common_data.lucky_word_data',
    'common_data.magic_field_data',
    'common_data.mail_questionare_base_data',
    'common_data.mail_questionare_data',
    'common_data.mail_questionare_relate_task_data',
    'common_data.mail_system_data',
    'common_data.main_city_hero_talk',
    'common_data.main_city_hero_voice',
    'common_data.main_city_time_duration_data',
    'common_data.mall_banner_data',
    'common_data.mall_banner_data_h52',
    'common_data.mall_banner_data_h52ea',
    'common_data.mall_banner_data_h52hmt',
    'common_data.mall_banner_data_h52naxx2gb',
    'common_data.mall_battle_fahion_data',
    'common_data.mall_battle_fashion_prop_data',
    'common_data.mall_dye_data',
    'common_data.mall_dye_data_h52',
    'common_data.mall_dye_data_h52ea',
    'common_data.mall_dye_data_h52naxx2gb',
    'common_data.mall_dye_keyword_chs_data',
    'common_data.mall_dye_keyword_pinyin_data',
    'common_data.mall_dye_keyword_pinyin_fl_data',
    'common_data.mall_dye_name_chs_data',
    'common_data.mall_dye_name_pinyin_data',
    'common_data.mall_dye_name_pinyin_fl_data',
    'common_data.mall_fashion_battle_base_data',
    'common_data.mall_fashion_battle_prop_base_data',
    'common_data.mall_fashion_data',
    'common_data.mall_fashion_data_h52',
    'common_data.mall_fashion_data_h52ea',
    'common_data.mall_fashion_data_h52hmt',
    'common_data.mall_fashion_data_h52naxx2gb',
    'common_data.mall_fashion_discount_base_data',
    'common_data.mall_fashion_discount_data',
    'common_data.mall_fashion_keyword_chs_data',
    'common_data.mall_fashion_keyword_pinyin_data',
    'common_data.mall_fashion_keyword_pinyin_fl_data',
    'common_data.mall_fashion_limit_data',
    'common_data.mall_fashion_limit_data_h52',
    'common_data.mall_fashion_limit_data_h52ea',
    'common_data.mall_fashion_limit_data_h52naxx2gb',
    'common_data.mall_fashion_name_chs_data',
    'common_data.mall_fashion_name_pinyin_data',
    'common_data.mall_fashion_name_pinyin_fl_data',
    'common_data.mall_gift_data',
    'common_data.mall_gift_data_h52',
    'common_data.mall_gift_data_h52ea',
    'common_data.mall_gift_data_h52hmt',
    'common_data.mall_gift_data_h52naxx2gb',
    'common_data.mall_gift_gen_data',
    'common_data.mall_gift_keyword_chs_data',
    'common_data.mall_gift_keyword_pinyin_data',
    'common_data.mall_gift_keyword_pinyin_fl_data',
    'common_data.mall_gift_name_chs_data',
    'common_data.mall_gift_name_pinyin_data',
    'common_data.mall_gift_name_pinyin_fl_data',
    'common_data.mall_hero_data',
    'common_data.mall_hero_data_h52',
    'common_data.mall_hero_data_h52ea',
    'common_data.mall_hero_data_h52hmt',
    'common_data.mall_hero_data_h52naxx2gb',
    'common_data.mall_hero_keyword_chs_data',
    'common_data.mall_hero_keyword_pinyin_data',
    'common_data.mall_hero_keyword_pinyin_fl_data',
    'common_data.mall_hero_name_chs_data',
    'common_data.mall_hero_name_pinyin_data',
    'common_data.mall_hero_name_pinyin_fl_data',
    'common_data.mall_keyword_recommend_data',
    'common_data.mall_mystery_shop_data',
    'common_data.mall_mystery_shop_data_h52',
    'common_data.mall_mystery_shop_data_h52ea',
    'common_data.mall_mystery_shop_data_h52hmt',
    'common_data.mall_mystery_shop_data_h52naxx2gb',
    'common_data.mall_pet_data',
    'common_data.mall_pet_data_h52',
    'common_data.mall_pet_data_h52ea',
    'common_data.mall_pet_data_h52naxx2gb',
    'common_data.mall_present_discount_data',
    'common_data.mall_recommend_data',
    'common_data.mall_recommend_data_h52',
    'common_data.mall_recommend_data_h52ea',
    'common_data.mall_recommend_data_h52hmt',
    'common_data.mall_recommend_data_h52naxx2gb',
    'common_data.mall_redeem_gift_data',
    'common_data.mall_rune_desc_data',
    'common_data.mall_rune_item_data',
    'common_data.mall_rune_roll_data',
    'common_data.mall_tag_color_data',
    'common_data.mall_voucher_data',
    'common_data.mall_wheel_desc_data',
    'common_data.mall_wheel_item_data',
    'common_data.mall_wheel_probability_data',
    'common_data.mall_wheel_probability_data_h52',
    'common_data.mall_wheel_probability_data_h52ea',
    'common_data.mall_wheel_probability_data_h52hmt',
    'common_data.mall_wheel_probability_data_h52naxx2gb',
    'common_data.mall_wheel_reward_data',
    'common_data.mall_wheel_roll_data',
    'common_data.mall_wheel_roll_data_h52',
    'common_data.mall_wheel_roll_data_h52ea',
    'common_data.mall_wheel_roll_data_h52hmt',
    'common_data.mall_wheel_roll_data_h52naxx2gb',
    'common_data.mall_wheel_shop_data',
    'common_data.manjusaka_gift_bag_data',
    'common_data.manjusaka_lottery_data',
    'common_data.manjusaka_lottery_reward_data',
    'common_data.manjusaka_other_data',
    'common_data.manjusaka_setting_data',
    'common_data.manjusaka_skill_point_exchange_data',
    'common_data.manjusaka_skill_voice_data',
    'common_data.manjusaka_week_reward_data',
    'common_data.map_area_data',
    'common_data.map_info_base_data',
    'common_data.map_msg_voice_data',
    'common_data.match_bp_ai_ban_hero_data',
    'common_data.match_bp_ai_sel_hero_data',
    'common_data.match_bp_auto_added_hero_data',
    'common_data.match_kd_data',
    'common_data.match_kd_weight_data',
    'common_data.match_overtime_global_tips_date',
    'common_data.match_overtime_tips_data',
    'common_data.match_param_cate1_data',
    'common_data.match_parameter_data',
    'common_data.match_score_calculation_data',
    'common_data.match_score_convergence_data',
    'common_data.match_score_qualify_weight_data',
    'common_data.match_team_weight_data',
    'common_data.match_temp_fake_match_data',
    'common_data.match_unprepared_punish_time_data',
    'common_data.max_qualify_in_time_title_data',
    'common_data.mayday2023_avg_talk_data',
    'common_data.misc_data',
    'common_data.monster_base_val_data',
    'common_data.monster_fashion_item_data',
    'common_data.monster_growth_level_data',
    'common_data.monster_info_ets_data',
    'common_data.monster_kill_gold_exp_data',
    'common_data.monster_skill_data',
    'common_data.monster_tower_gold_exp_data',
    'common_data.music_beat_data',
    'common_data.mzsh_accessories_base_data',
    'common_data.mzsh_accessories_data',
    'common_data.mzsh_voice_diy_anim_mapping_data',
    'common_data.mzsh_voice_diy_battle_mapping_data',
    'common_data.mzsh_voice_diy_compare_data',
    'common_data.na_battle_pass_rank_last_season_reward_data',
    'common_data.na_battle_pass_rank_season_reward_data',
    'common_data.na_battle_pass_rank_week_reward_data',
    'common_data.name_color_map_data',
    'common_data.nationday_2023_miscellaneous_data',
    'common_data.netease_vip_gift_data',
    'common_data.netease_vip_mall_gift_data',
    'common_data.netease_vip_mall_task_data',
    'common_data.netease_vip_privilege_gift_data',
    'common_data.netease_vip_recharge_gift_data',
    'common_data.new_battlepass_buy_data',
    'common_data.new_battlepass_buy_display_data',
    'common_data.new_battlepass_exp_data',
    'common_data.new_battlepass_full_level_excitation_data',
    'common_data.new_battlepass_invitee_reward_data',
    'common_data.new_battlepass_inviter_reward_data',
    'common_data.new_battlepass_param_data',
    'common_data.new_battlepass_propaganda_interface_data',
    'common_data.new_battlepass_reward_data',
    'common_data.new_battlepass_season_open_data',
    'common_data.new_battlepass_shop_data',
    'common_data.new_battlepass_task_data',
    'common_data.new_china_week_free_hero_data',
    'common_data.new_city_poster_base_data',
    'common_data.new_city_poster_data',
    'common_data.new_player_ai_data',
    'common_data.new_player_daily_sign_data',
    'common_data.new_player_daily_sign_para_data',
    'common_data.new_player_daily_sign_plus_data',
    'common_data.new_player_free_hero_data',
    'common_data.new_player_match_backflow_cate1_data',
    'common_data.new_player_match_backflow_data',
    'common_data.new_player_match_shunt_cate1_data',
    'common_data.new_player_match_shunt_data',
    'common_data.new_player_sign_act_group_data',
    'common_data.new_player_sign_reward_data',
    'common_data.new_year_lucky_turntable_data',
    'common_data.new_year_random_wish_data',
    'common_data.new_year_share_reward_data',
    'common_data.new_year_wish_reward_data',
    'common_data.newbie1_round_data',
    'common_data.newbie1_round_data_S1',
    'common_data.newbie2_round_data',
    'common_data.newbie2_round_data_S1',
    'common_data.newbie_round_data',
    'common_data.newbie_round_data_S1',
    'common_data.newbie_train_tasks_data',
    'common_data.newbie_tutorial_data',
    'common_data.newbie_welfare_tab_data',
    'common_data.newyear_goldfish_daily_reward_base_data',
    'common_data.newyear_goldfish_daily_reward_data',
    'common_data.newyear_goldfish_talk_data',
    'common_data.newyear_main_hall_data',
    'common_data.newyear_main_hall_predict_data',
    'common_data.newyear_main_hall_sign_data',
    'common_data.newyear_wish_box_help_pop_data',
    'common_data.newyear_wish_daily_limit_data',
    'common_data.newyear_wish_goods_data',
    'common_data.newyear_wish_liveness_data',
    'common_data.newyear_wish_price_data',
    'common_data.newyear_wish_probability_data',
    'common_data.newyear_wish_reset_pop_data',
    'common_data.newyear_wish_reward_data',
    'common_data.newyear_wish_time_limit_data',
    'common_data.newyear_wish_timed_wish_sign_data',
    'common_data.newyear_wish_transform_data',
    'common_data.newyear_wish_transform_new_data',
    'common_data.newyear_wish_update_data',
    'common_data.newyear_wish_weight_merge_data',
    'common_data.next_discount_time_data',
    'common_data.nickname_sens_word_data',
    'common_data.normal_question_data',
    'common_data.not_ready_punish_data',
    'common_data.notice_system_data',
    'common_data.novice_2023_everyday_course_data',
    'common_data.novice_2023_everyday_task_data',
    'common_data.novice_2023_exp_hero_data',
    'common_data.novice_2023_first_pay_reward_data',
    'common_data.novice_2023_hero_deiscount_data',
    'common_data.novice_2023_level_reward_data',
    'common_data.novice_2023_lottery_data',
    'common_data.novice_2023_lottery_pool_prob_data',
    'common_data.novice_2023_qualifylevel_reward_data',
    'common_data.novice_2023_recommend_hero_data',
    'common_data.novice_2023_signin_data',
    'common_data.novice_2023_trail_reward_data',
    'common_data.novice_day_task_data',
    'common_data.novice_fashion_pool_data',
    'common_data.novice_gift_bag_data',
    'common_data.novice_gift_rune_data',
    'common_data.novice_gift_star_data',
    'common_data.novice_level_reward_data',
    'common_data.novice_pay_welfare_data',
    'common_data.novice_recomend_reward',
    'common_data.obstacle_data',
    'common_data.obstacle_setting_data',
    'common_data.offset_data',
    'common_data.open_level_data',
    'common_data.opening_sfx_item_base_data',
    'common_data.opening_sfx_item_data',
    'common_data.ornament_item_base_data',
    'common_data.ornament_item_data',
    'common_data.pack_tools_data',
    'common_data.pad_chat_custom_data',
    'common_data.pad_chat_detail_data',
    'common_data.pad_chat_hero_data',
    'common_data.pad_chat_test_data',
    'common_data.passive_skill_data',
    'common_data.passive_skill_data_chicken',
    'common_data.passive_skill_data_cpw',
    'common_data.passive_skill_data_ct',
    'common_data.passive_skill_data_hxw',
    'common_data.passive_skill_data_qy',
    'common_data.passive_skill_data_tb',
    'common_data.passive_skill_data_ylq',
    'common_data.passive_skill_data_zwc',
    'common_data.passive_skill_rts_data',
    'common_data.patch_ui_audio_data',
    'common_data.patch_ui_bg_base_data',
    'common_data.patch_ui_bg_data',
    'common_data.pet_action_data',
    'common_data.pet_action_data_h52',
    'common_data.pet_action_data_h52ea',
    'common_data.pet_action_data_h52naxx2gb',
    'common_data.pet_data',
    'common_data.pet_data_h52',
    'common_data.pet_data_h52ea',
    'common_data.pet_data_h52naxx2gb',
    'common_data.pet_dye_data',
    'common_data.pet_dye_data_h52',
    'common_data.pet_dye_data_h52ea',
    'common_data.pet_dye_data_h52naxx2gb',
    'common_data.pj_poolno_timeline_data',
    'common_data.pj_raffle_pro_data',
    'common_data.pj_reward_items_data',
    'common_data.pj_reward_show_data',
    'common_data.pj_ticket_price_data',
    'common_data.pj_turntable_pro_data',
    'common_data.player_match_param_data',
    'common_data.player_upgrade_process_data',
    'common_data.player_voice_33_data',
    'common_data.poke_achievement_data',
    'common_data.poke_achievement_data_S1',
    'common_data.poke_achievement_data_S2',
    'common_data.poke_base_val_data',
    'common_data.poke_base_val_data_S1',
    'common_data.poke_base_val_data_S2',
    'common_data.poke_card_hero_id_data',
    'common_data.poke_card_star_level_base_val_data',
    'common_data.poke_card_value_data',
    'common_data.poke_hero_val_range_data',
    'common_data.poke_hero_val_range_data_S1',
    'common_data.poke_hero_val_range_data_S2',
    'common_data.poke_monster_val_data',
    'common_data.poke_monster_val_data_S1',
    'common_data.poke_pos_data',
    'common_data.poke_pos_data_S1',
    'common_data.poke_pos_data_S2',
    'common_data.poke_star_base_val_data',
    'common_data.poke_star_base_val_data_S1',
    'common_data.poke_star_base_val_data_S2',
    'common_data.poker_achievement_data',
    'common_data.poker_achievement_exp_data',
    'common_data.poker_achv_data',
    'common_data.poker_achv_data_S1',
    'common_data.poker_achv_reward_data',
    'common_data.poker_achv_reward_data_S1',
    'common_data.poker_activity_hot_base_data',
    'common_data.poker_activity_hot_data',
    'common_data.poker_activity_notice_base_data',
    'common_data.poker_activity_notice_data',
    'common_data.poker_all_point_giving_data',
    'common_data.poker_atk_sfx_item_data',
    'common_data.poker_base_level_up_data',
    'common_data.poker_base_level_up_data_S1',
    'common_data.poker_base_level_up_data_S2',
    'common_data.poker_base_level_upgrade_data',
    'common_data.poker_battle_effect_data',
    'common_data.poker_battle_event_data',
    'common_data.poker_battlepass_config_data',
    'common_data.poker_battlepass_data',
    'common_data.poker_battlepass_day_task_data',
    'common_data.poker_battlepass_exchange_shop_data',
    'common_data.poker_battlepass_week_task_data',
    'common_data.poker_card_back_item_data',
    'common_data.poker_card_level_data',
    'common_data.poker_card_point_data',
    'common_data.poker_club_ac_reward_data',
    'common_data.poker_club_activity_data',
    'common_data.poker_club_activity_team_add_data',
    'common_data.poker_club_const_data',
    'common_data.poker_club_extend_data',
    'common_data.poker_club_hero_talk_data',
    'common_data.poker_club_item_show_data',
    'common_data.poker_club_level_data',
    'common_data.poker_club_match_reward_data',
    'common_data.poker_club_match_season_reward_data',
    'common_data.poker_club_power_data',
    'common_data.poker_club_refresh_cost_data',
    'common_data.poker_club_role_reward_data',
    'common_data.poker_club_school_data',
    'common_data.poker_club_score_data',
    'common_data.poker_club_season_activity_rank_reward_data',
    'common_data.poker_club_season_score_rank_reward_data',
    'common_data.poker_club_store_base_data',
    'common_data.poker_club_task_desc_data',
    'common_data.poker_club_week_activity_rank_reward_data',
    'common_data.poker_emotion_config_data',
    'common_data.poker_emotion_item_data',
    'common_data.poker_enchanting_data',
    'common_data.poker_entry_level_data',
    'common_data.poker_equipment_data',
    'common_data.poker_equipment_quality_data',
    'common_data.poker_fetter_data',
    'common_data.poker_func_ele_data',
    'common_data.poker_head_icon_frame_item_data',
    'common_data.poker_head_icon_item_data',
    'common_data.poker_hero_card_tag_data',
    'common_data.poker_hero_data',
    'common_data.poker_hero_items_data',
    'common_data.poker_hero_quality_data',
    'common_data.poker_hero_rank_score_data',
    'common_data.poker_introduce_data',
    'common_data.poker_item_basic_data',
    'common_data.poker_joker_point_calc_act_data',
    'common_data.poker_joker_point_calc_cond_data',
    'common_data.poker_joker_point_calc_func_data',
    'common_data.poker_level_data',
    'common_data.poker_lottery_cb_pool_const_data',
    'common_data.poker_lottery_cb_pool_data',
    'common_data.poker_lottery_cb_pool_desc_data',
    'common_data.poker_lottery_cb_pool_prob_data',
    'common_data.poker_lottery_cb_pool_reward_data',
    'common_data.poker_lottery_perm_pool_const_data',
    'common_data.poker_lottery_perm_pool_data',
    'common_data.poker_lottery_perm_pool_desc_data',
    'common_data.poker_lottery_perm_pool_prob_data',
    'common_data.poker_lottery_perm_pool_reward_data',
    'common_data.poker_lottery_perm_pool_store_data',
    'common_data.poker_lottery_up_pool_const_data',
    'common_data.poker_lottery_up_pool_data',
    'common_data.poker_lottery_up_pool_desc_data',
    'common_data.poker_lottery_up_pool_prob_data',
    'common_data.poker_lottery_up_pool_reward_data',
    'common_data.poker_lv_base_val_data',
    'common_data.poker_lv_func_ele_data',
    'common_data.poker_lv_score_data',
    'common_data.poker_mail_questionare_data',
    'common_data.poker_mall_card_back_data',
    'common_data.poker_mall_card_table_data',
    'common_data.poker_mall_data',
    'common_data.poker_mall_gift_data',
    'common_data.poker_mall_player_data',
    'common_data.poker_mall_rec_data',
    'common_data.poker_match_punish_data',
    'common_data.poker_misc_item_data',
    'common_data.poker_money_data',
    'common_data.poker_newbie_battle_exp_data',
    'common_data.poker_newbie_recommend_data',
    'common_data.poker_novice_config_data',
    'common_data.poker_novice_level_reward_data',
    'common_data.poker_novice_signin_reward_data',
    'common_data.poker_novice_tasks_data',
    'common_data.poker_pack_item_data',
    'common_data.poker_pay_data',
    'common_data.poker_player_break_data',
    'common_data.poker_player_develop_action_data',
    'common_data.poker_player_develop_action_icon_data',
    'common_data.poker_player_develop_biography_data',
    'common_data.poker_player_develop_break_data',
    'common_data.poker_player_develop_hero_break_data',
    'common_data.poker_player_develop_hero_level_data',
    'common_data.poker_player_develop_info_data',
    'common_data.poker_player_develop_level_data',
    'common_data.poker_player_develop_unlock_item_data',
    'common_data.poker_player_develop_upgrade_props_data',
    'common_data.poker_player_develop_upgrade_tag_data',
    'common_data.poker_player_develop_voice_data',
    'common_data.poker_player_info_data',
    'common_data.poker_player_item_data',
    'common_data.poker_player_level_data',
    'common_data.poker_player_startegy_data',
    'common_data.poker_poster_data',
    'common_data.poker_qualify_dan_data',
    'common_data.poker_qualify_level_data',
    'common_data.poker_qualify_level_unlock_data',
    'common_data.poker_qualify_rank_score_data',
    'common_data.poker_qualify_season_change_data',
    'common_data.poker_qualify_season_data',
    'common_data.poker_rank_score_calcz_data',
    'common_data.poker_ranking_point_data',
    'common_data.poker_ranking_score_data',
    'common_data.poker_recommend_data',
    'common_data.poker_scene_data',
    'common_data.poker_scene_item_data',
    'common_data.poker_season_active_reward_data',
    'common_data.poker_season_level_reward_data',
    'common_data.poker_share_data',
    'common_data.poker_star_mat_data',
    'common_data.poker_table_item_data',
    'common_data.poker_tag_data',
    'common_data.poker_talent_card_data',
    'common_data.poker_talent_card_faction_data',
    'common_data.poker_talent_card_quality_data',
    'common_data.poker_talent_card_type_data',
    'common_data.poker_talent_reroll_data',
    'common_data.poker_tarot_attribute_data',
    'common_data.poker_tarot_card_data',
    'common_data.poker_tarot_card_equ_type_data',
    'common_data.poker_tarot_card_quality_data',
    'common_data.poker_tiaozi_offset_config_data',
    'common_data.poker_token_data',
    'common_data.poker_winstreak_score_rate_data',
    'common_data.political_sens_word_data',
    'common_data.pop_questionnaire_condition_data',
    'common_data.popup_description_data',
    'common_data.popup_description_text_data',
    'common_data.preload_model_data',
    'common_data.preload_sfx_poker_data',
    'common_data.preload_sfxes_data',
    'common_data.profession_label_data',
    'common_data.proficiency_item_score_data',
    'common_data.proficiency_lv_score_data',
    'common_data.project_info',
    'common_data.prop_extra_data',
    'common_data.pseudo_random_data',
    'common_data.push_notice_data',
    'common_data.qingming_panguan_time_data',
    'common_data.qualify_battle_nums_affect_shadow_score_cate1_data',
    'common_data.qualify_battle_nums_affect_shadow_score_data',
    'common_data.qualify_elo_k_weight_data',
    'common_data.qualify_highlight_data',
    'common_data.qualify_image_talk_data',
    'common_data.qualify_intimacy_affect_shadow_score_data',
    'common_data.qualify_level_data',
    'common_data.qualify_level_init_data',
    'common_data.qualify_level_old_data',
    'common_data.qualify_level_send_reward_data',
    'common_data.qualify_lose_days_affect_shadow_score_data',
    'common_data.qualify_match_combine_data',
    'common_data.qualify_match_param_data',
    'common_data.qualify_match_rank_tol_data',
    'common_data.qualify_match_rank_tol_data_hmt',
    'common_data.qualify_match_rank_tol_data_na',
    'common_data.qualify_match_scan_data',
    'common_data.qualify_match_shunt_cate1_data',
    'common_data.qualify_match_shunt_data',
    'common_data.qualify_match_team_weight_data',
    'common_data.qualify_match_unprepared_punish_time_data',
    'common_data.qualify_param_cate1_data',
    'common_data.qualify_prop_data',
    'common_data.qualify_score_item_data',
    'common_data.qualify_score_payback_data',
    'common_data.qualify_season_change_data',
    'common_data.qualify_season_story_data',
    'common_data.qualify_season_sub_story_data',
    'common_data.qualify_season_time_data',
    'common_data.qualify_segment_data',
    'common_data.qualify_store_chest_data',
    'common_data.qualify_store_const_data',
    'common_data.qualify_store_good_base_data',
    'common_data.qualify_store_good_data',
    'common_data.qualify_team_elo_addition_data',
    'common_data.qualify_team_legend_param_data',
    'common_data.qualify_win_rate_affect_elo_data',
    'common_data.qualify_wl_affect_elo_cate1_data',
    'common_data.qualify_wl_affect_elo_data',
    'common_data.questionnaire_reward_mail_data',
    'common_data.quick_chat_data',
    'common_data.quick_chat_item_base_data',
    'common_data.quick_chat_item_data',
    'common_data.quick_operation_data',
    'common_data.random_couplets_data',
    'common_data.random_item_data',
    'common_data.random_name_cht_data',
    'common_data.random_name_data',
    'common_data.random_name_en_data',
    'common_data.random_name_p_data',
    'common_data.random_talk_data',
    'common_data.random_wish_data',
    'common_data.rank_list_storage_param_data',
    'common_data.rank_reward_item_1_data',
    'common_data.rebate_exchange_const_data',
    'common_data.rebate_exchange_data',
    'common_data.recall_info_data',
    'common_data.recall_sfx_item_base_data',
    'common_data.recall_sfx_item_data',
    'common_data.recallback_qualify_protect_data',
    'common_data.recallback_useable_fashion_list_data',
    'common_data.recallback_useable_hero_list_data',
    'common_data.recommend_skill_levelup_data',
    'common_data.recycle_shop_config_data',
    'common_data.recycle_shop_pool_data',
    'common_data.recycle_shop_refresh_data',
    'common_data.red_envelope_data',
    'common_data.refresh_kfc_trap_data',
    'common_data.refuse_message_data',
    'common_data.render_quality_cpu_data',
    'common_data.render_quality_gpu_data',
    'common_data.render_quality_model_data',
    'common_data.report_battle_config_data',
    'common_data.report_check_newbie_data',
    'common_data.report_data',
    'common_data.report_equipment_check_data',
    'common_data.report_history_score_judge_data',
    'common_data.report_judge_fake_data',
    'common_data.report_judge_hero_coefficient_data',
    'common_data.report_judge_hero_data',
    'common_data.report_judge_hero_type_coefficient_data',
    'common_data.report_judge_hero_type_data',
    'common_data.report_judge_multiple_newbie_data',
    'common_data.report_judge_multiple_older_data',
    'common_data.report_judge_observation_coefficient_data',
    'common_data.report_judge_single_newbie_data',
    'common_data.report_judge_single_older_data',
    'common_data.report_mail_data',
    'common_data.report_one_sided_game_judge_data',
    'common_data.report_punish_score_data',
    'common_data.report_recall_protect_data',
    'common_data.report_reward_score_data',
    'common_data.reputation_grade_data',
    'common_data.restrain_equip_data',
    'common_data.reward_mail_data',
    'common_data.ridicule_sfx_item_base_data',
    'common_data.ridicule_sfx_item_data',
    'common_data.rts_skill_data',
    'common_data.rts_summoner_skill_hero_data',
    'common_data.rts_summoner_skill_soldier_data',
    'common_data.rune_data',
    'common_data.rune_default_plan_data',
    'common_data.rune_exp_hero_data',
    'common_data.rune_exp_item_data',
    'common_data.rune_exp_price_data',
    'common_data.rune_hero_default_plan_data',
    'common_data.rune_items_data',
    'common_data.rune_log_data',
    'common_data.score_description_data',
    'common_data.score_rules_data',
    'common_data.screen_effect_conf_data',
    'common_data.scuffle_buff_data',
    'common_data.scuffle_grass_point_data',
    'common_data.scuffle_open_time_data',
    'common_data.season_bullet_data',
    'common_data.season_change_config_data',
    'common_data.setting_quality_data',
    'common_data.sfi_interval_adjust_data',
    'common_data.sfi_interval_by_player_nums_data',
    'common_data.share_activity_conf_data',
    'common_data.shield_channel_data',
    'common_data.shield_data',
    'common_data.show_stage_misc_data',
    'common_data.show_stage_misc_data_S1',
    'common_data.show_stage_misc_data_S2',
    'common_data.sign_in_price_config_data',
    'common_data.sign_in_reward_config_data',
    'common_data.skill_data',
    'common_data.skill_filter_data',
    'common_data.skill_formulas',
    'common_data.skill_gen_data',
    'common_data.skill_item_data',
    'common_data.skill_sort_data',
    'common_data.sky_match_battle_num_rank_tol_1_data',
    'common_data.sky_match_battle_num_rank_tol_2_data',
    'common_data.sky_match_battle_num_rank_tol_3_data',
    'common_data.sky_match_battle_num_to_rank_tol_data',
    'common_data.sky_match_candi_ping_tol_data',
    'common_data.sky_match_cn_spec_candi_ping_tol_data',
    'common_data.sky_match_cn_spec_master_ping_tol_data',
    'common_data.sky_match_combine_data',
    'common_data.sky_match_hmt_global_match_const_data',
    'common_data.sky_match_hot_level_data',
    'common_data.sky_match_level_tol_data',
    'common_data.sky_match_master_ping_tol_data',
    'common_data.sky_match_na_candi_ping_tol_data',
    'common_data.sky_match_na_hmt_ping_data',
    'common_data.sky_match_na_master_ping_tol_data',
    'common_data.sky_match_na_na_ai_qualify_tol_data',
    'common_data.sky_match_na_na_ai_tol_data',
    'common_data.sky_match_na_na_ping_data',
    'common_data.sky_match_na_qualify_candi_ping_tol_data',
    'common_data.sky_match_na_qualify_master_ping_tol_data',
    'common_data.sky_match_na_sgp_ai_qualify_tol_data',
    'common_data.sky_match_na_sgp_ai_tol_data',
    'common_data.sky_match_param_data',
    'common_data.sky_match_qualify_candi_ping_tol_data',
    'common_data.sky_match_qualify_cn_spec_candi_ping_tol_data',
    'common_data.sky_match_qualify_cn_spec_master_ping_tol_data',
    'common_data.sky_match_qualify_master_ping_tol_data',
    'common_data.sky_match_rank_tol_data',
    'common_data.sky_match_region_shadow_score_data',
    'common_data.sky_match_scan_chicken_data',
    'common_data.sky_match_scan_data',
    'common_data.sky_match_separate_server_param_data',
    'common_data.sky_match_shunt_cate1_data',
    'common_data.sky_match_shunt_data',
    'common_data.sky_match_skill_ks_data',
    'common_data.sky_match_time_out_data',
    'common_data.sky_match_tol_scale_data',
    'common_data.sky_match_tol_secondary_unit_para_data',
    'common_data.sky_match_type_data',
    'common_data.sky_match_wait_keep_data',
    'common_data.soldier_kill_gold_exp_data',
    'common_data.sp_hero_giving_activity_data',
    'common_data.sp_hero_giving_recycle_data',
    'common_data.sp_temp_item_data',
    'common_data.spec_activity_send_reward_mail_data',
    'common_data.special_acti_reward_data',
    'common_data.special_battle_field_gold_config_data',
    'common_data.special_continuous_kill_config_data',
    'common_data.special_fashion_card_param_data',
    'common_data.special_hero_kill_exp_extra_data',
    'common_data.special_hero_kill_gold_exp_data',
    'common_data.special_monster_kill_gold_exp_data',
    'common_data.special_monster_tower_gold_exp_data',
    'common_data.special_screen_ui_adaption_data',
    'common_data.special_soldier_kill_gold_exp_data',
    'common_data.specific_round_data',
    'common_data.spheres.s00001',
    'common_data.spheres.s00002',
    'common_data.spheres.s00003',
    'common_data.spheres.s00004',
    'common_data.spheres.s00005',
    'common_data.spheres.s00006',
    'common_data.spheres.s00007',
    'common_data.spheres.s00008',
    'common_data.spheres.s00009',
    'common_data.spheres.s00010',
    'common_data.spheres.s00011',
    'common_data.spheres.s00012',
    'common_data.spheres.s00013',
    'common_data.spheres.s00014',
    'common_data.spheres.s00015',
    'common_data.spheres.s00016',
    'common_data.spheres.s00017',
    'common_data.spheres.s00031',
    'common_data.spheres.s00032',
    'common_data.spheres.s00033',
    'common_data.spheres.s00034',
    'common_data.spheres.s00035',
    'common_data.spheres.s00036',
    'common_data.spheres.s00037',
    'common_data.spheres.s00041',
    'common_data.spheres.s00042',
    'common_data.spheres.s00043',
    'common_data.spheres.s00044',
    'common_data.spheres.s00051',
    'common_data.spheres.s00052',
    'common_data.spheres.s00053',
    'common_data.spheres.s00054',
    'common_data.spheres.s00055',
    'common_data.spheres.s00056',
    'common_data.spheres.s00060',
    'common_data.spheres.s00061',
    'common_data.spheres.s00063',
    'common_data.spheres.s00064',
    'common_data.spheres.s00066',
    'common_data.spheres.s00067',
    'common_data.spheres.s00068',
    'common_data.spheres.s00069',
    'common_data.spheres.s00070',
    'common_data.spheres.s00071',
    'common_data.spheres.s00072',
    'common_data.spheres.s00073',
    'common_data.spheres.s00074',
    'common_data.spheres.s00075',
    'common_data.spheres.s00076',
    'common_data.spheres.s00077',
    'common_data.spheres.s00078',
    'common_data.spheres.s00079',
    'common_data.spheres.s00080',
    'common_data.spheres.s00081',
    'common_data.spheres.s00082',
    'common_data.spheres.s00083',
    'common_data.spheres.s00084',
    'common_data.spheres.s00085',
    'common_data.spheres.s00121',
    'common_data.spheres.s00402',
    'common_data.spheres.s00999',
    'common_data.spheres.s01001',
    'common_data.spheres.s01002',
    'common_data.spheres.s01003',
    'common_data.spheres.s01004',
    'common_data.spheres.s01005',
    'common_data.spheres.s01032',
    'common_data.spheres.s01033',
    'common_data.spheres.s01034',
    'common_data.spheres.s01035',
    'common_data.spheres.s01036',
    'common_data.spheres.s01403',
    'common_data.spheres.s01500',
    'common_data.spheres.s01501',
    'common_data.spheres.s01502',
    'common_data.spheres.s01503',
    'common_data.spheres.s01504',
    'common_data.spheres.s01510',
    'common_data.spheres.s01511',
    'common_data.spheres.s01801',
    'common_data.spheres.s02000',
    'common_data.spheres.s09998',
    'common_data.spheres.s09999',
    'common_data.spring_2024_bp_data',
    'common_data.spring_2024_npc_data',
    'common_data.spring_2024_other_acti_data',
    'common_data.spring_battle_2022_battle_const_conf_data',
    'common_data.spring_battle_2022_char_data',
    'common_data.spring_battle_2022_doc_char_data',
    'common_data.spring_battle_2022_doc_data',
    'common_data.spring_battle_2022_doc_music_data',
    'common_data.spring_battle_2022_doc_prop_data',
    'common_data.spring_battle_2022_doc_reward_data',
    'common_data.spring_battle_2022_hangup_exp_data',
    'common_data.spring_battle_2022_hangup_reward_data',
    'common_data.spring_battle_2022_jianwen_data',
    'common_data.spring_battle_2022_jianwen_reward_data',
    'common_data.spring_battle_2022_level_data',
    'common_data.spring_battle_2022_level_detail_data',
    'common_data.spring_battle_2022_result_fail_tip_data',
    'common_data.spring_battle_2022_skill_data',
    'common_data.spring_battle_2022_skill_effect_data',
    'common_data.spring_battle_2022_tasks_ll_data',
    'common_data.spring_battle_2022_tasks_yr_data',
    'common_data.spring_battle_ability_trans_formula_data',
    'common_data.spring_battle_lv_balance_data',
    'common_data.spring_battle_upgrad_ability_data',
    'common_data.spring_festival_painting_dye_data',
    'common_data.spring_festival_painting_lottery_data',
    'common_data.spring_festival_painting_reword_data',
    'common_data.spring_trap_data',
    'common_data.standard_combat_data',
    'common_data.summon_data',
    'common_data.summon_pool_data',
    'common_data.summoner_skill_ins_data',
    'common_data.task_2021_data',
    'common_data.team_elo_addition_data',
    'common_data.team_recommend_data',
    'common_data.test_server_achievement_rank_score_data',
    'common_data.test_server_hero_score_rank_score_data',
    'common_data.test_server_init_rank_score_data',
    'common_data.test_server_init_rank_score_param_data',
    'common_data.test_server_win_rank_score_data',
    'common_data.thanksgiving_coin_exchange_data',
    'common_data.thanksgiving_cook_reward_data',
    'common_data.thanksgiving_ingredients_data',
    'common_data.thanksgiving_recipe_data',
    'common_data.thanksgiving_share_reward_data',
    'common_data.title_avg_review_base_data',
    'common_data.title_chapter_show_data',
    'common_data.title_glory_base_data',
    'common_data.title_item_base_data',
    'common_data.title_item_data',
    'common_data.title_wall_main_base_data',
    'common_data.token_money_data',
    'common_data.tower_prefab_data',
    'common_data.trap_prefab_data',
    'common_data.trigger_data',
    'common_data.tutorial_battle_score_data',
    'common_data.tutorial_redirect_rules_data',
    'common_data.tutorial_reward_data',
    'common_data.tutorial_score_data',
    'common_data.tutorial_test_mid_data',
    'common_data.tutorial_test_new_data',
    'common_data.tutorial_test_old_data',
    'common_data.ui_audio_data',
    'common_data.ui_part_show_data',
    'common_data.undercover_6v6_shunt_data',
    'common_data.undercover_battle_progress_data',
    'common_data.undercover_comment_data',
    'common_data.utilty_res2treeid_data',
    'common_data.utilty_res_args_data',
    'common_data.uucode_data',
    'common_data.valentine_2019_hero_data',
    'common_data.valentine_2019_pair_data',
    'common_data.valentine_2019_stage_data',
    'common_data.valentine_reward_data',
    'common_data.version_adjust_config_data',
    'common_data.version_adjust_instruction_data',
    'common_data.vip_data',
    'common_data.vip_desc_data',
    'common_data.vip_reward_data',
    'common_data.vip_rule_data',
    'common_data.warning_item_data',
    'common_data.webo_day_sign_data',
    'common_data.webo_operate_reward_data',
    'common_data.wechat_day_sign_data',
    'common_data.wechat_gift_id_items_data',
    'common_data.wechat_operate_reward_data',
    'common_data.week_activity_data',
    'common_data.week_free_hero_data',
    'common_data.week_free_hero_ea_data',
    'common_data.weekend_discount_item_data',
    'common_data.weekend_fashion_card_data',
    'common_data.weekend_fashion_card_open_time_data',
    'common_data.weekend_teaming_base_data',
    'common_data.weekend_teaming_data',
    'common_data.weekly_report_consts_data',
    'common_data.weekly_report_keyword_data',
    'common_data.weekly_report_recommend_hero_data',
    'common_data.weibo_reward_data',
    'common_data.win_rank_season_time_data',
    'common_data.win_rate_affect_elo_data',
    'common_data.win_streak_score_data',
    'common_data.wish_lottery_exchange_base_data',
    'common_data.wish_lottery_exchange_data',
    'common_data.wish_lottery_param_data',
    'common_data.wish_lottery_pool_data',
    'common_data.wish_lottery_pool_weight_data',
    'common_data.wish_lottery_prob_data',
    'common_data.wish_lottery_weight_reward_data',
    'common_data.wishing_card_sign_data',
    'common_data.wl_affect_elo_cate1_data',
    'common_data.wl_affect_elo_data',
    'common_data.word_stat_data',
    'common_data.work_makeshop_data',
    'common_data.world_chat_report_data',
    'common_data.wwise_audio_data',
    'common_data.wwise_count_helper',
    'common_data.wwise_sound_info',
    'common_data.xiliang_swimwear_reward_data',
    'common_data.yiliya_activity_bp_data',
    'common_data.yiliya_activity_bubble_data',
    'common_data.yiliya_activity_code_word_data',
    'common_data.yiliya_activity_config_data',
    'common_data.yiliya_activity_sayhello_data',
    'common_data.yiliya_activity_sign_data',
    'common_data.yiliya_permanent_config_data',
    'common_data.yiliya_permanent_exchange_data',
    'common_data.yiliya_permanent_lottery_data',
    'common_data.yiliya_permanent_shop_data',
    'common_data.yuanbao_pay_ad_data',
    'common_data.yuanbao_pay_ad_old_data',
    'common_data.yuanbao_pay_allysdk_data',
    'common_data.yuanbao_pay_ios_data',
    'common_data.yuanbao_pay_ios_old_data',
    'common_data.yuanbao_pay_redirect_data',
    'common_data.zone_const_data',
    'common_data.zone_const_data_h52',
    'common_data.zone_const_data_h52ea',
    'common_data.zone_const_data_h52hmt',
    'common_data.zone_const_data_h52naxx2gb',
    'common_data.zone_ct_data',
    'common_data.zone_hot_data',
    'common_data.zone_hot_time_data',
    'common_data.zone_popularity_data',
    'common_data.zone_prop_data',
))

def _safe_game_module_label(name):
    try:
        label = name.decode("ascii") if isinstance(name, bytes) else name
        if not isinstance(label, STRING) or not 1 <= len(label) <= 240:
            return "<invalid>"
        if any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_." for char in label):
            return "<invalid>"
        return label
    except Exception:
        return "<invalid>"


KINDS = ('Hero', 'AIHero', 'PlayerHero', 'Monster', 'MonsterHome', 'Tower',
         'PlayerSummon', 'MonsterSummon', 'PlayerEye', 'Wall')
PROPERTIES = ('level', 'exp', 'hp', 'mp', 'gold', 'total_gold',
              'revive_time', 'death_operation', 'has_dead', 'isDead', 'equipment',
              'kill', 'dead', 'assist', 'kill_num', 'dead_num', 'assist_num',
              'shield', 'owner_id', 'summon_id')
STATE_METHODS = {'state_add': '_add_state', 'state_remove': '_remove_state',
                 'state_consume': '_consume_state', 'state_refresh': '_refresh_state'}

OFFLINE_FORMULA_PATH_HINTS = {'common_data.heros.h00012': {184: (('92a02669fc70a52575664c91f85c8ecf1422327cc4ce66d697a653c0e19923e6',
                                     1,
                                     0,
                                     ('atk_boxes', 1, 'attack_building_power')),),
                              186: (('93096d19c2b4b590e620383e746991aa1abdd76669ee83d43bb222a1451139e4',
                                     1,
                                     0,
                                     ('atk_boxes', 1, 'attack_power')),),
                              214: (('92a02669fc70a52575664c91f85c8ecf1422327cc4ce66d697a653c0e19923e6',
                                     1,
                                     0,
                                     ('atk_boxes', 2, 'attack_building_power')),),
                              216: (('08db2845c2ae86f3668ac17a55f5de0ed779ad67843c30ee3c6784558c85fbc4',
                                     1,
                                     0,
                                     ('atk_boxes', 2, 'attack_soldier_power')),),
                              1684: (('92a02669fc70a52575664c91f85c8ecf1422327cc4ce66d697a653c0e19923e6',
                                      2,
                                      0,
                                      ('atk_boxes', 1, 'attack_building_power')),),
                              1686: (('93096d19c2b4b590e620383e746991aa1abdd76669ee83d43bb222a1451139e4',
                                      2,
                                      0,
                                      ('atk_boxes', 1, 'attack_power')),),
                              1714: (('92a02669fc70a52575664c91f85c8ecf1422327cc4ce66d697a653c0e19923e6',
                                      2,
                                      0,
                                      ('atk_boxes', 2, 'attack_building_power')),),
                              1716: (('08db2845c2ae86f3668ac17a55f5de0ed779ad67843c30ee3c6784558c85fbc4',
                                      2,
                                      0,
                                      ('atk_boxes', 2, 'attack_soldier_power')),),
                              3233: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      3,
                                      0,
                                      ('aim_sfx_scale', 2)),),
                              3359: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      3,
                                      0,
                                      ('offset_list', 1, 'max_distance')),),
                              3364: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      3,
                                      0,
                                      ('offset_list', 1, 'offset', 2)),),
                              3388: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      3,
                                      0,
                                      ('skill_radius',)),),
                              3714: (('33fc44de6f4f4b167c83d956a81b0395108cd26a7b401d504cdea3202a06092d',
                                      4,
                                      0,
                                      ('cd',)),),
                              3871: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      4,
                                      0,
                                      ('skill_radius',)),),
                              3945: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      5,
                                      0,
                                      ('aim_sfx_scale', 0)),),
                              3946: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      5,
                                      0,
                                      ('aim_sfx_scale', 1)),),
                              3947: (('0cd50ea0a60938760c00ae08071a74a3b710174a020ef582f51f01ea1f76aaaf',
                                      5,
                                      0,
                                      ('aim_sfx_scale', 2)),),
                              4249: (('8f832f0f755f1e3db983ac17bac39d62e56af36219934267bc906d203d3b3013',
                                      5,
                                      0,
                                      ('atk_events', 'py_atk_5_2', 'motor_info', 'eff_scale')),),
                              4311: (('0e7bf7ea923c8622462f308e486ae2ad55abd25b2dc038d730725e5e474fc225',
                                      5,
                                      0,
                                      ('cd',)),),
                              4467: (('67b01a846e2775aebb2f652e6e67a7ce673f389af76cf0e292407da348ea543c',
                                      6,
                                      0,
                                      ('atk_boxes', 1, 'attack_power')),),
                              4510: (('67b01a846e2775aebb2f652e6e67a7ce673f389af76cf0e292407da348ea543c',
                                      6,
                                      0,
                                      ('atk_boxes', 2, 'attack_power')),),
                              5490: (('583fdd6c706d6e18e402bd306298624eb88fbe7ee58f0fd9aab985d4c91947f6',
                                      6,
                                      0,
                                      ('cd',)),),
                              5519: (('31f7033c3af28e42ac3ea9860831e59c490e5ebeecb5b9cd074352ecb6868622',
                                      6,
                                      0,
                                      ('energy_cost_map', 1)),),
                              5882: (('67b01a846e2775aebb2f652e6e67a7ce673f389af76cf0e292407da348ea543c',
                                      8,
                                      0,
                                      ('atk_boxes', 1, 'attack_power')),),
                              5925: (('67b01a846e2775aebb2f652e6e67a7ce673f389af76cf0e292407da348ea543c',
                                      8,
                                      0,
                                      ('atk_boxes', 2, 'attack_power')),),
                              6849: (('583fdd6c706d6e18e402bd306298624eb88fbe7ee58f0fd9aab985d4c91947f6',
                                      8,
                                      0,
                                      ('cd',)),),
                              6878: (('31f7033c3af28e42ac3ea9860831e59c490e5ebeecb5b9cd074352ecb6868622',
                                      8,
                                      0,
                                      ('energy_cost_map', 1)),)},
 'common_data.heros.h00013': {252: (('92a02669fc70a52575664c91f85c8ecf1422327cc4ce66d697a653c0e19923e6',
                                     1,
                                     0,
                                     ('atk_boxes', 1, 'attack_building_power')),),
                              299: (('ae19e6557793d9e2e7a110c7729643ab6362b029b6d9ff0fa902b2b444341dc9',
                                     1,
                                     0,
                                     ('atk_boxes', 2, 'blood_suck')),),
                              702: (('92a02669fc70a52575664c91f85c8ecf1422327cc4ce66d697a653c0e19923e6',
                                     2,
                                     0,
                                     ('atk_boxes', 1, 'attack_building_power')),),
                              745: (('ae19e6557793d9e2e7a110c7729643ab6362b029b6d9ff0fa902b2b444341dc9',
                                     2,
                                     0,
                                     ('atk_boxes', 2, 'blood_suck')),),
                              1119: (('92a02669fc70a52575664c91f85c8ecf1422327cc4ce66d697a653c0e19923e6',
                                      3,
                                      0,
                                      ('atk_boxes', 1, 'attack_building_power')),),
                              1163: (('ae19e6557793d9e2e7a110c7729643ab6362b029b6d9ff0fa902b2b444341dc9',
                                      3,
                                      0,
                                      ('atk_boxes', 2, 'blood_suck')),),
                              1546: (('cbc5bee207a30e6a6f65772523c6335ec83bc3419b41daae6a91ba40f7c01176',
                                      4,
                                      0,
                                      ('atk_boxes', 1, 'attack_building_power')),),
                              1548: (('20abc446cad7a3edc3ca0fbb3805c698717446cf20c01394af01dcde68393888',
                                      4,
                                      0,
                                      ('atk_boxes', 1, 'attack_power')),),
                              2592: (('d42ecf86a89c0add25c8bad3bdc60d113c878f7e0bc5e6fdd181fba9b25dcfaf',
                                      7,
                                      0,
                                      ('atk_boxes', 1, 'attack_power')),),
                              2631: (('a0f971df5a238b3895a78fee1ba94cacca5270a8c1b939e0c09d1c8a7c8443c1',
                                      7,
                                      0,
                                      ('atk_boxes', 2, 'attack_power')),),
                              3137: (('d42ecf86a89c0add25c8bad3bdc60d113c878f7e0bc5e6fdd181fba9b25dcfaf',
                                      8,
                                      0,
                                      ('atk_boxes', 1, 'attack_power')),),
                              3177: (('a0f971df5a238b3895a78fee1ba94cacca5270a8c1b939e0c09d1c8a7c8443c1',
                                      8,
                                      0,
                                      ('atk_boxes', 2, 'attack_power')),),
                              3707: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('aim_sfx_scale', 0)),),
                              3708: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('aim_sfx_scale', 1)),),
                              3709: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('aim_sfx_scale', 2)),),
                              3753: (('53bf23f9ca2125d25fef9f7e3b7ddef4707f499f9f6e3db84a9c55d7c7987aad',
                                      9,
                                      0,
                                      ('atk_boxes', 2, 'attack_power')),),
                              3773: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('atk_boxes', 2, 'radius')),),
                              3800: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('atk_boxes', 4, 'min_radius')),),
                              3809: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('atk_boxes', 4, 'radius')),),
                              3967: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('atk_events',
                                       'py_atk_9_1',
                                       'warning_circle_info',
                                       'effect_scale',
                                       0)),),
                              3968: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('atk_events',
                                       'py_atk_9_1',
                                       'warning_circle_info',
                                       'effect_scale',
                                       1)),),
                              3969: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      0,
                                      ('atk_events',
                                       'py_atk_9_1',
                                       'warning_circle_info',
                                       'effect_scale',
                                       2)),),
                              4938: (('4bf5134ee95558c92880871f14cafcc6642bc461616bbe6e1403526668da3244',
                                      19,
                                      0,
                                      ('atk_boxes', 1, 'attack_power')),),
                              4997: (('a0f971df5a238b3895a78fee1ba94cacca5270a8c1b939e0c09d1c8a7c8443c1',
                                      19,
                                      0,
                                      ('atk_boxes', 3, 'attack_power')),),
                              5683: (('31f7033c3af28e42ac3ea9860831e59c490e5ebeecb5b9cd074352ecb6868622',
                                      19,
                                      0,
                                      ('energy_cost_map', 1)),),
                              6293: (('104a6e0878975d6cd54edaf65e9ddd552ca5fa7dd16cadd0803eae4e6c6dad38',
                                      9,
                                      10,
                                      ('atk_boxes', 2, 'attack_power')),),
                              6322: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      10,
                                      ('atk_boxes', 5, 'min_radius')),),
                              6331: (('c4da1aa94ff28bf4d677277942ea4a2b1fc377201d27c1ab64741bea6232ffcd',
                                      9,
                                      10,
                                      ('atk_boxes', 5, 'radius')),)},
 'common_data.heros.h34020': {102: (('d1bfd3992decc796ad5505bb37b98e7fc023274db26c6a0c5c6ff42ae9f2a0a4',
                                     1,
                                     0,
                                     ('atk_boxes', 1, 'attack_power')),),
                              103: (('93096d19c2b4b590e620383e746991aa1abdd76669ee83d43bb222a1451139e4',
                                     1,
                                     0,
                                     ('atk_boxes', 1, 'attack_soldier_power')),)}}


# Fixed local Trap code tree, including names, constants and raw NeoX bytecode.
# Source: script.npk entry3879, entities/client/Trap.py; never peer-provided.
TRAP_VISUAL_CODE_FINGERPRINT = ('create_birth_sfx',
 1,
 4,
 3,
 ('self', 'bdict', 'birth_sfx', 'loadfinish_callback'),
 ('space',
  'data',
  'get',
  'area',
  'prop',
  'dunid',
  'ownercamp',
  'moba',
  'player',
  'camp',
  'list',
  'use_init_pos',
  'position',
  'moba_utils',
  'is_in_chicken_mode',
  'play_sfx',
  'True',
  'birth_sfx_handler'),
 (),
 ('self',
  'regular_sfx',
  'regular_sfx_scale',
  'regular_sfx_offset',
  'regular_sfx_yaw',
  'init_pos',
  'play_regular_sfx'),
 12,
 551,
 '50822e9511f6ff2b8d542d68a9538bc43d51ebcb1d8c0c70b7ec807ca479c533',
 (('NoneType', None),
  ('str', 'traps'),
  ('str', 'regular_sfx_enemy'),
  ('str', ''),
  ('str', 'regular_sfx'),
  ('str', 'regular_sfx_scale'),
  ('float', 1.0),
  ('str', 'regular_sfx_offset'),
  ('int', 0),
  ('str', 'regular_sfx_yaw'),
  ('int', 1),
  ('str', 'init_pos'),
  ('int', 2),
  ('code',
   ('play_regular_sfx',
    0,
    1,
    19,
    ('regular_loadfinish_callback',),
    ('is_destroyed',
     'play_sfx',
     'False',
     'moba',
     'combatOffline',
     'client_replay',
     'server',
     'client_entity_loaded'),
    ('self', 'init_pos', 'regular_sfx', 'regular_sfx_scale', 'regular_sfx_offset', 'regular_sfx_yaw'),
    (),
    8,
    105,
    '2d06ee52ad2b9855d2bdc1ba1f654f152d942789dcf9d5aab47ba79cb8367d48',
    (('NoneType', None),
     ('code',
      ('regular_loadfinish_callback',
       1,
       1,
       19,
       ('effect_handler',),
       ('check_aoi',),
       ('self',),
       (),
       1,
       14,
       '6330f7c6194237f85496fac203e3d5508fb819cfd8cdd90722cecb122d10459c',
       (('NoneType', None),)))))),
  ('str', 'birth_sfx_enemy'),
  ('str', 'birth_sfx'),
  ('code',
   ('loadfinish_callback',
    1,
    2,
    19,
    ('effect_handler', 'life_time'),
    ('_is_destroyed',
     'effect_instance',
     'get_effect_life',
     'is_destroyed',
     'add_timer',
     'birth_sfx_handler',
     'check_aoi'),
    ('self', 'play_regular_sfx'),
    (),
    3,
    99,
    'd8f578e28f96c258a21d9bdf265a0662c715ad095ce9ef8774c80c033167e04a',
    (('NoneType', None),))),
  ('tuple', (('int', 0), ('int', 0), ('int', 0)))))


def _trap_visual_code_fingerprint(code):
    from hashlib import sha256
    raw = code.co_code
    if not isinstance(raw, bytes):
        raw = raw.encode('latin1')
    def constant(value):
        if hasattr(value, 'co_code'):
            return ('code', _trap_visual_code_fingerprint(value))
        if isinstance(value, tuple):
            return ('tuple', tuple(constant(item) for item in value))
        if isinstance(value, STRING):
            return ('str', value)
        return (type(value).__name__, value)
    return (code.co_name, code.co_argcount, code.co_nlocals, code.co_flags,
            tuple(code.co_varnames), tuple(code.co_names), tuple(code.co_freevars),
            tuple(code.co_cellvars), code.co_stacksize, len(raw),
            sha256(raw).hexdigest(), tuple(constant(value) for value in code.co_consts))


class _TrapVisualMoba(object):
    __slots__ = ('_moba', '_owner', '_trap')

    def __init__(self, moba, owner, trap):
        self._moba = moba
        self._owner = weakref.ref(owner)
        self._trap = trap

    def __getattr__(self, name):
        value = getattr(self._moba, name)
        if name == 'client_replay' and not value:
            owner = self._owner()
            if (owner is not None and owner.running and not owner.host
                    and self._trap.space is owner.space
                    and self._trap.server is None):
                # In this exact local code tree, client_replay only guards the
                # visual-ready RPC after play_sfx. Evaluate at callback time:
                # a real server appearing during asset loading still receives it.
                status = getattr(owner, 'trap_visual_ready_guard', None)
                if status is not None:
                    status['skipped_missing_server'] += 1
                return True
        return value


def copy_birth_data(value, depth=0):
    # Copy containers without invoking native objects' pickle/deepcopy hooks.
    if depth > 24:
        raise ValueError('creation data nesting limit')
    if isinstance(value, dict):
        return {k: copy_birth_data(v, depth+1) for k,v in value.items()}
    if isinstance(value, list):
        return [copy_birth_data(v, depth+1) for v in value]
    if isinstance(value, tuple):
        return tuple(copy_birth_data(v, depth+1) for v in value)
    return value


class _FormulaPrewarm(object):
    """One sorted-module pass, retaining the resolver's reverse-child DFS."""
    NODE_LIMIT = 250000
    def __init__(self, owner):
        self.owner = weakref.ref(owner)
        self.clock = getattr(time, 'monotonic', time.time)
        self.modules = None
        self.cursor = 0
        self.priority_modules = []
        self.priority_cursor = 0
        self.primary_only = False
        self.module = None
        self.name = None
        self.stack = []
        self.collect = None
        self.commit = None
        self.seen = set()
        self.found = {}
        self.cancelled = False
        self.releasing = None
        self.module_cleanup = False
        self.known_hero_modules = {}
        self.suspended_module = None
        self.next_module_poll = 0.0
        self.requested_hero_modules = set()
        self.lineup_hero_leaves = set('h%05d' % entry['hero_id']
            for entry in owner.config.get('lineup', ())
            if isinstance(entry.get('hero_id'), INTEGER) and not isinstance(entry.get('hero_id'), bool))

    @staticmethod
    def is_hero_module(name):
        if not name.startswith(('common_data.heros.', 'common_data.heroes_imba.',
                                'common_data.heroes_fire.', 'common_data.heroes_33.')):
            return False
        parts = name.split('.')
        return (len(parts) == 3 and parts[0] == 'common_data'
                and parts[1] in ('heros', 'heroes_imba', 'heroes_fire', 'heroes_33')
                and len(parts[2]) == 6 and parts[2][0] == 'h' and parts[2][1:].isdigit())

    def request_module(self, name, urgent=False):
        # Discovery observes loaded tables, while actual native entities and
        # the configured lineup determine which primary tables need warming.
        if not self.is_hero_module(name):
            return False
        module = sys.modules.get(name)
        if module is None:
            return False
        if urgent:
            self.requested_hero_modules.add(name)
        leaf = name.rsplit('.', 1)[-1]
        eligible = name in self.requested_hero_modules or leaf in self.lineup_hero_leaves
        if not eligible:
            self.known_hero_modules[name] = module
            return False
        owner = self.owner()
        if owner is None:
            return False
        pending = self.priority_modules[self.priority_cursor:]
        if name in pending:
            if urgent:
                position = self.priority_modules.index(name, self.priority_cursor)
                target = self.priority_cursor + (1 if self.primary_only and self.module is not None else 0)
                if leaf == 'h00000':
                    target = len(self.priority_modules)-1
                if position != target and position >= self.priority_cursor + (1 if self.primary_only and self.module is not None else 0):
                    self.priority_modules.pop(position)
                    self.priority_modules.insert(target, name)
                    return True
            return False
        if (self.known_hero_modules.get(name) is module
                and owner.formula_module_completed(name, module)):
            return False
        rearm = self.cancelled
        if rearm:
            if (owner.formula_prewarm_status.get('reason') != 'completed'
                    or not owner.running or owner.error or owner.outcome or owner.completed
                    or owner.formula_module_completed(name, module)):
                return False
            # Only the new actual hero is scanned after global completion.
            self.modules, self.cursor = [], 0
            self.priority_modules, self.priority_cursor = [], 0
            self.primary_only = False
            self.known_hero_modules.update((label, completed)
                for label, completed in owner.formula_completed_modules.items()
                if self.is_hero_module(label) and sys.modules.get(label) is completed)
            self.cancelled = False
            self.next_module_poll = self.clock() + .25
            owner.formula_prewarm_status.update(active=True, reason=None, phase='pending')
        self.known_hero_modules[name] = module
        target = self.priority_cursor + (1 if self.primary_only and self.module is not None else 0)
        if not urgent or leaf == 'h00000':
            target = len(self.priority_modules)
        self.priority_modules.insert(target, name)
        if rearm:
            try:
                owner.moba.callback(1./60, self.step)
            except Exception:
                self.cancel('schedule_failed', immediate=True)
                return False
        return True

    def refresh_loaded_heroes(self, owner):
        for name in list(sys.modules):
            if self.is_hero_module(name):
                self.request_module(name)
        status = owner.formula_prewarm_status
        status['priority_modules'] = len(self.priority_modules)
        status['total_modules'] = len(self.modules) + len(self.priority_modules)
        # A late primary table must not wait behind a large unrelated client
        # table. Suspend its incremental traversal without publishing its
        # partial fallback results, then resume the exact frontier unchanged.
        if (self.priority_cursor < len(self.priority_modules) and not self.primary_only
                and self.module is not None and self.suspended_module is None):
            self.suspended_module = (self.module, self.name, self.stack, self.collect,
                self.commit, self.seen, self.found, self.module_cleanup)
            self.module = self.name = self.collect = self.commit = None
            self.stack, self.seen, self.found = [], set(), {}
            self.module_cleanup = False

    def cancel(self, reason, immediate=False):
        if not immediate and reason in ('node_limit', 'data_changed', 'module_changed'):
            self.releasing = reason
            self.commit = None
            owner = self.owner()
            if owner is not None:
                owner.formula_prewarm_status.update(phase='cleanup', reason=reason)
            return
        self.cancelled = True
        self.suspended_module = None
        self.known_hero_modules.clear()
        self.stack = []
        self.collect = self.commit = self.module = self.modules = None
        self.seen.clear()
        self.found.clear()
        owner = self.owner()
        if owner is not None:
            owner.formula_prewarm_status.update(active=False, reason=reason, phase=reason)
            if reason in ('stopped', 'finished'):
                owner.formula_prewarm_index.clear()
                owner.formula_hero_aliases.clear()
                owner.formula_completed_modules.clear()

    def release_one(self, release_modules=False):
        # Release temporary frontier/seen allocations incrementally as well;
        # clearing a 250k-entry set in one callback defeats a work-time budget.
        if self.collect is not None:
            if self.collect[2]:
                self.collect[2].pop()
            else:
                self.collect = None
        elif self.stack:
            if self.stack[-1]:
                self.stack[-1].pop()
            else:
                self.stack.pop()
        elif self.found:
            self.found.popitem()
        elif self.seen:
            self.seen.pop()
        elif release_modules and self.suspended_module is not None:
            # Cancellation must release a paused global frontier under the
            # same per-step budget as the current primary traversal. Normal
            # successful module cleanup leaves the suspended frontier intact.
            (self.module, self.name, self.stack, self.collect, self.commit,
                self.seen, self.found, self.module_cleanup) = self.suspended_module
            self.suspended_module = None
            self.commit = None
            self.module_cleanup = False
        elif release_modules and self.modules:
            self.modules.pop()
        else:
            return True
        return False

    @staticmethod
    def items(value):
        return iter(value.iteritems()) if hasattr(value, 'iteritems') else iter(value.items())

    def record(self, owner, value, path):
        if not callable(value) or id(value) in self.found:
            return
        defining = getattr(value, '__module__', '') or ''
        if not defining.startswith(('common_data.', 'client_data.')) or sys.modules.get(defining) is None:
            return
        reference = (self.name, path)
        if not owner.formula_reference_matches(reference, value):
            return
        try:
            identity = weakref.ref(value)
            weak = True
        except TypeError:
            identity, weak = value, False  # Retained only until this module completes.
        self.found[id(value)] = (identity, weak, reference)
        if self.primary_only and defining != self.name:
            # This positive identity proof is independent of completeness or
            # canonical fallback order. Publish it on first visit rather than
            # waiting for the rest of a large native table to finish.
            owner.remember_expanded_formula_alias(value, reference)

    def advance(self, owner):
        if self.releasing is not None:
            if self.release_one(release_modules=True):
                self.cancel(self.releasing, immediate=True)
            return
        if self.module_cleanup:
            if sys.modules.get(self.name) is not self.module:
                self.cancel('module_changed')
                return
            if self.release_one():
                self.module_cleanup = False
                # Python 2 native modules need not support weakrefs. These
                # already-loaded static modules are retained only for this
                # battle and identity-checked after reload, then cleared on stop.
                owner.formula_completed_modules[self.name] = self.module
                self.module = None
                if self.primary_only:
                    self.priority_cursor += 1
                else:
                    self.cursor += 1
                owner.formula_prewarm_status['modules'] += 1
            return
        if self.commit is not None:
            if sys.modules.get(self.name) is not self.module:
                self.cancel('module_changed')
                return
            try:
                identity, weak, reference = next(self.commit)
            except StopIteration:
                self.commit = None
                self.module_cleanup = True
                return
            value = identity() if weak else identity
            if value is not None and owner.formula_reference_matches(reference, value):
                if getattr(value, '__module__', '') == self.name:
                    primary = owner.formula_paths.get(id(value))
                    if primary is None or not owner.formula_reference_matches((self.name, primary), value):
                        owner.formula_paths[id(value)] = reference[1]
                        owner.remember_formula_value(value)
                if not self.primary_only:
                    # Priority work can publish defining-module paths, whose
                    # original resolver priority is unconditional. Fallback
                    # aliases are published only by the sorted canonical pass.
                    previous = owner.formula_prewarm_index.get(id(value))
                    if (previous is None or not owner.formula_reference_matches(previous[1], value)
                            or reference[0] < previous[1][0]):
                        owner.formula_prewarm_index[id(value)] = (identity if weak else None, reference)
            return
        if self.collect is not None:
            iterator, parent, children, root = self.collect
            try:
                key, value = next(iterator)
            except StopIteration:
                self.stack.append(children)
                self.collect = None
                return
            if not root or not key.startswith('__'):
                children.append((value, parent+[key]))
            return
        if self.stack:
            if not self.stack[-1]:
                self.stack.pop()
                return
            value, path = self.stack[-1].pop()
            # find_formula_path checks target identity before its depth/seen
            # guards, so a callable at depth 16 is still a valid positive path.
            self.record(owner, value, path)
            if len(path) >= 16 or id(value) in self.seen:
                return
            self.seen.add(id(value))
            owner.formula_prewarm_status['nodes'] += 1
            if len(self.seen) > self.NODE_LIMIT:
                self.cancel('node_limit')
                return
            if isinstance(value, dict):
                self.collect = (self.items(value), path, [], False)
            elif isinstance(value, (tuple, list)):
                self.collect = (iter(enumerate(value)), path, [], False)
            return
        if self.module is not None:
            values = self.found.itervalues() if hasattr(self.found, 'itervalues') else self.found.values()
            self.commit = iter(values)
            return
        self.primary_only = self.priority_cursor < len(self.priority_modules)
        if not self.primary_only and self.suspended_module is not None:
            (self.module, self.name, self.stack, self.collect, self.commit,
                self.seen, self.found, self.module_cleanup) = self.suspended_module
            self.suspended_module = None
            return
        if not self.primary_only and self.cursor >= len(self.modules):
            self.cancel('completed')
            return
        name = (self.priority_modules[self.priority_cursor] if self.primary_only
                else self.modules[self.cursor])
        module = sys.modules.get(name)
        if module is None:
            if self.primary_only:
                self.priority_cursor += 1
            else:
                self.cursor += 1
            return
        self.name, self.module = name, module
        self.collect = (self.items(vars(module)), [], [], True)

    def step(self):
        if self.cancelled:
            return
        owner = self.owner()
        if owner is None:
            self.cancel('stopped')
            return
        if not owner.running or owner.error or owner.outcome or owner.completed:
            self.cancel('finished')
            return
        started = self.clock()
        try:
            if self.modules is None:
                self.modules = sorted(name for name in sys.modules
                    if name.startswith(('common_data.', 'client_data.')) and sys.modules.get(name) is not None)
                # These tables contain the lambdas needed by first combat.
                # Scan only already-loaded modules: never import or invoke data.
                # This pass publishes primary paths only; the global fallback
                # pass retains the exact original module ordering.
                folders = ('common_data.heros.', 'common_data.heroes_imba.',
                           'common_data.heroes_fire.', 'common_data.heroes_33.')
                ids = [entry.get('hero_id') for entry in owner.config.get('lineup', ())]
                wanted = ['h%05d' % hero_id for hero_id in ids if isinstance(hero_id, INTEGER)]
                # Shared hero0 has a large inherited graph. Actual lineup
                # and other already-loaded concrete heroes need first-use
                # paths before this shared table's exhaustive scan.
                wanted.append('h00000')
                def priority(name):
                    leaf = name.rsplit('.', 1)[-1]
                    return (wanted.index(leaf) if leaf in wanted[:-1] else
                            (len(wanted) if leaf == 'h00000' else len(wanted)-1), name)
                loaded_heroes = [name for name in self.modules if self.is_hero_module(name)]
                self.priority_modules = sorted((name for name in loaded_heroes
                    if name.rsplit('.', 1)[-1] in self.lineup_hero_leaves
                    or name in self.requested_hero_modules), key=priority)
                self.known_hero_modules.update((name, sys.modules.get(name)) for name in loaded_heroes)
                owner.formula_prewarm_status['priority_modules'] = len(self.priority_modules)
                owner.formula_prewarm_status['total_modules'] = len(self.modules) + len(self.priority_modules)
            if started >= self.next_module_poll:
                self.refresh_loaded_heroes(owner)
                self.next_module_poll = started + .25
            operations = 0
            while not self.cancelled and operations < 512 and self.clock()-started < .001:
                self.advance(owner)
                operations += 1
        except Exception:
            # Static tables may still be loading. Preserve the ordinary resolver;
            # never publish a partial module or fail the battle for warmup work.
            self.cancel('data_changed')
        elapsed = max(0.0, self.clock()-started) * 1000.0
        status = owner.formula_prewarm_status
        status['max_step_ms'] = max(status['max_step_ms'], elapsed)
        status['last_step_ms'] = elapsed
        status['indexed'] = len(owner.formula_prewarm_index)
        status['completed_modules'] = len(owner.formula_completed_modules)
        if not self.cancelled:
            status['phase'] = ('cleanup' if self.releasing or self.module_cleanup else
                ('collect' if self.collect is not None else ('publish' if self.commit is not None else 'visit')))
            try:
                owner.moba.callback(1./60, self.step)
            except Exception:
                self.cancel('schedule_failed', immediate=True)


class WorldSync(HeroSync):
    def __init__(self, config):
        super(WorldSync, self).__init__(config)
        self.adapter_name = 'server-authority-v1'
        self.ids = {}
        self.retired_ids = {}
        self.retired_by_native = {}
        self.next_id = 11
        self.pending_events = []
        self.event_seq = 0
        self.event_ack = 0
        self.replaying = None
        self.outcome = None
        self.last_frame = None
        self.hooked_classes = set()
        self.birth_data = {}
        self.waiting_event = None
        self.original_local = getattr(self.moba, 'combatLocal', False)
        self.invoking = set()
        self.formula_paths = {}
        self.formula_modules = {}
        self.formula_values = {}
        self.formula_lazy_modules = []
        self.formula_prewarm_index = {}
        self.formula_hero_aliases = {}
        self.formula_completed_modules = {}
        self.formula_prewarm = None
        self.formula_prewarm_started = False
        self.formula_prewarm_status = dict(active=False, modules=0, nodes=0, indexed=0,
            completed_modules=0, total_modules=0, phase='pending', reason=None, last_step_ms=0.0, max_step_ms=0.0)
        self.stats = dict(spawn=0, despawn=0, skill=0, volume=0, death=0, revive=0, outcome=0, rejected_input=0)
        self.stats.update({kind: 0 for kind in STATE_METHODS})
        self.volume_diagnostics = dict(created=0, suppressed=0, force_sync=0)
        self.event_actors = {}
        self.seeded_states = set()
        self.stats['state_seed'] = 0
        self.purchase_actor = None
        self.completed = False
        self.trap_visual_ready_guard = dict(state='pending', skipped_missing_server=0)
        # Main-thread replay is separate from the WheelTimer network pump.
        self.guest_events = {}
        self.guest_snapshot = None
        self.guest_event_token = None
        self.guest_event_frame = None
        self.guest_event_stats = dict(frames=0, events=0, snapshots=0,
            last_step_ms=0.0, max_step_ms=0.0, max_event_ms=0.0,
            max_snapshot_ms=0.0, budget_yields=0)

    def encode(self, value, depth=0):
        if depth > 24:
            raise ValueError('native data nesting limit')
        if value is None or isinstance(value, (bool, float) + INTEGER):
            return value
        if callable(value):
            module_name = getattr(value, '__module__', '') or ''
            name = getattr(value, '__name__', '')
            module = sys.modules.get(module_name)
            # Only reference existing named formulas in this build's data
            # modules. Never serialize bytecode, evaluate text, or import a
            # module outside the fixed locally packaged data catalog.
            if module_name.startswith(('common_data.', 'client_data.')) and module is not None and getattr(module, name, None) is value:
                return {'$data_function': [module_name, name]}
            if module_name.startswith(('common_data.', 'client_data.')) and module is not None:
                identity = id(value)
                value_ref = self.formula_values.get(identity)
                same_value = value_ref is not None and value_ref() is value
                if value_ref is not None and not same_value:
                    # A dead/reused callable identity must not inherit its cache.
                    self.formula_paths.pop(identity, None)
                    self.formula_modules.pop(identity, None)
                    self.formula_values.pop(identity, None)
                path = self.formula_paths.get(identity)
                if path is not None and not self.formula_reference_matches((module_name, path), value):
                    self.formula_paths.pop(identity, None)
                    self.formula_completed_modules.pop(module_name, None)
                    path = None
                # A successful fallback already gives the exact native formula.
                # Validate it before rescanning a potentially huge defining
                # module. The live path identity check is sufficient even for
                # native callables that do not support weak references.
                reference = self.formula_modules.get(identity)
                if reference is not None and not self.formula_reference_matches(reference, value):
                    self.formula_modules.pop(identity, None)
                    reference = None
                if path is None and reference is None:
                    inherited = self.expanded_formula_alias_reference(value)
                    if inherited is not None:
                        # Keep this proof separate from ordinary positive
                        # caches: validate the expanded decoder root on every
                        # use, including module reloads or manager changes.
                        return {'$formula_path': [inherited[0], self.encode(inherited[1], depth+1)]}
                    warmed = self.prewarmed_formula_reference(value, module_name)
                    # A matching defining-module path already has canonical
                    # priority. A fallback still needs the completed defining
                    # traversal, so partial warmup cannot displace its path.
                    if warmed is not None and (warmed[0] == module_name
                            or self.formula_module_completed(module_name, module)):
                        reference = warmed
                        self.formula_modules[identity] = reference
                        self.remember_formula_value(value)
                if path is None and reference is not None:
                    return {'$formula_path': [reference[0], self.encode(reference[1], depth+1)]}
                if path is None:
                    hinted = self.offline_formula_hint_reference(value, module_name)
                    if hinted is not None:
                        # The manager can replace expanded data independently
                        # of raw module.DATA. Keep hints in the cache whose
                        # raw + decoder identity is revalidated on every use.
                        self.remember_expanded_formula_alias(value, hinted)
                        return {'$formula_path': [hinted[0], self.encode(hinted[1], depth+1)]}
                if path is None:
                    path = self.find_formula_path(module, value)
                    if path is not None:
                        self.formula_paths[identity] = path
                        self.remember_formula_value(value)
                if path is not None:
                    return {'$formula_path': [module_name, self.encode(path, depth+1)]}
                # Hero data inherits shared formulas into other already loaded
                # tables; the defining module may no longer retain the value.
                if reference is None:
                    reference = self.prewarmed_formula_reference(value, module_name)
                    if reference is not None:
                        self.formula_modules[identity] = reference
                        self.remember_formula_value(value)
                if reference is None:
                    for candidate_name in sorted(sys.modules):
                        if candidate_name == module_name or not candidate_name.startswith(('common_data.', 'client_data.')):
                            continue
                        candidate = sys.modules.get(candidate_name)
                        if candidate is None:
                            continue
                        candidate_path = self.find_formula_path(candidate, value)
                        if candidate_path is not None:
                            reference = (candidate_name, candidate_path)
                            self.formula_modules[identity] = reference
                            self.remember_formula_value(value)
                            break
                if reference is not None:
                    return {'$formula_path': [reference[0], self.encode(reference[1], depth+1)]}
            raise TypeError('unbound native formula: %s.%s' % (module_name, name))
        if isinstance(value, STRING):
            if value == self.space.id:
                return {'$space': True}
            if value in self.ids:
                return {'$entity': self.ids[value]}
            if value in self.retired_by_native:
                return {'$entity': self.retired_by_native[value]}
            if value in self.avatar_ids:
                return {'$avatar': self.avatar_ids[value]}
            return value.decode('utf8') if isinstance(value, bytes) else value
        if hasattr(value, 'dict'):
            value = value.dict()
        elif hasattr(value, 'list'):
            value = value.list()
        if isinstance(value, dict):
            return {'$map': [[self.encode(k, depth+1), self.encode(v, depth+1)] for k,v in value.items()]}
        if isinstance(value, tuple):
            return {'$tuple': [self.encode(v, depth+1) for v in value]}
        if isinstance(value, list):
            return [self.encode(v, depth+1) for v in value]
        if all(hasattr(value, attr) for attr in ('x', 'y', 'z')):
            return {'$vector': [float(value.x), float(value.y), float(value.z)]}
        if type(value).__name__ == 'matrix':
            return {'$matrix': [[float(value.get(row, col)) for col in range(4)] for row in range(4)]}
        raise TypeError('unsupported native value: ' + type(value).__name__)

    def ensure_game_data_module(self, module_name):
        label = _safe_game_module_label(module_name)
        if label == '<invalid>' or not label.startswith(('common_data.', 'client_data.')):
            raise ValueError('formula module is not allowed game data: %s' % label)
        module_name = label
        module = sys.modules.get(module_name)
        if module is not None:
            # Keep compatibility with existing loaded game data, including
            # modules not eligible for an on-demand import.
            return module
        if module_name not in GAME_DATA_MODULE_CATALOG:
            raise ValueError('formula module absent from packaged catalog: %s' % label)
        try:
            # An exact build-time member is loaded by this app's local importer.
            # Never import a module merely because its incoming prefix matches.
            __import__(module_name)
        except Exception as error:
            # A custom importer must not leave a partially initialized target
            # eligible for the loaded-module compatibility path on retry.
            sys.modules.pop(module_name, None)
            raise ValueError('local formula module load failed: %s (%s)' % (label, type(error).__name__))
        module = sys.modules.get(module_name)
        if module is None:
            raise ValueError('local formula module missing after load: %s' % label)
        self.remember_formula_lazy_module(module_name)
        return module

    def remember_formula_lazy_module(self, module_name):
        loaded = getattr(self, 'formula_lazy_modules', None)
        if loaded is None:
            loaded = []
            self.formula_lazy_modules = loaded
        if module_name not in loaded and len(loaded) < 64:
            loaded.append(module_name)

    def formula_path_root(self, module_name, path):
        label = _safe_game_module_label(module_name)
        parts = label.split('.')
        hero_folders = ('heros', 'heroes_imba', 'heroes_fire', 'heroes_33')
        is_hero = (len(parts) == 3 and parts[0] == 'common_data'
            and parts[1] in hero_folders and parts[2].startswith('h')
            and parts[2][1:].isdigit())
        expanded_skill_path = (len(path) >= 4 and path[0] == 'DATA' and path[1] == 'skills'
            and isinstance(path[2], INTEGER) and not isinstance(path[2], bool)
            and isinstance(path[3], INTEGER) and not isinstance(path[3], bool))
        if expanded_skill_path and is_hero and label in GAME_DATA_MODULE_CATALOG:
            hero_id = int(parts[2][1:])
            if 'h%05d' % hero_id != parts[2]:
                raise ValueError('invalid local hero module: %s' % label)
            manager_name = 'common_script.HeroDataMgr'
            manager_module = sys.modules.get(manager_name)
            if manager_module is None:
                try:
                    # This manager name is a fixed local dependency, never a
                    # name selected by an incoming formula marker.
                    __import__('common_script.HeroDataMgr')
                except Exception as error:
                    raise ValueError('local hero data manager unavailable: %s (%s)' % (label, type(error).__name__))
                manager_module = sys.modules.get(manager_name)
            manager = getattr(manager_module, 'hero_data_manager', None)
            get_data = getattr(manager, 'get_hero_data', None)
            folders = getattr(manager_module, 'HERO_DATA_FOLDER_BY_MODE', None)
            moba = getattr(self, 'moba', None) or sys.modules.get('moba')
            if not callable(get_data) or not isinstance(folders, dict) or moba is None or not hasattr(moba, 'server_mode'):
                raise ValueError('local hero data context unavailable: %s' % label)
            expected_folder = folders.get(moba.server_mode, 'heros')
            if expected_folder != parts[1]:
                raise ValueError('hero formula mode mismatch: %s' % label)
            try:
                data = get_data(hero_id)
            except Exception as error:
                raise ValueError('local hero formula data failed: %s (%s)' % (label, type(error).__name__))
            if not isinstance(data, dict):
                raise ValueError('local hero formula data unavailable: %s' % label)
            # The manager expands skill ranks and merges hero0 shared skills.
            # Its cached result is authoritative; raw module.DATA may be stale,
            # cleared, or a newly imported unexpanded table.
            self.remember_formula_lazy_module(label)
            return {'DATA': data}
        return vars(self.ensure_game_data_module(module_name))

    def decode(self, value):
        if isinstance(value, dict):
            if '$vector' in value:
                import math3d
                return math3d.vector(*value['$vector'])
            if '$matrix' in value:
                import math3d
                rows = value['$matrix']
                if len(rows) != 4 or any(len(row) != 4 for row in rows):
                    raise ValueError('invalid transform matrix')
                matrix = math3d.matrix()
                for row in range(4):
                    for col in range(4):
                        matrix.set(row, col, rows[row][col])
                return matrix
            if '$formula_path' in value:
                module_name, encoded_path = value['$formula_path']
                path = self.decode(encoded_path)
                if not isinstance(path, list) or not 1 <= len(path) <= 16:
                    raise ValueError('invalid game formula path: %s' % _safe_game_module_label(module_name))
                if not isinstance(path[0], STRING) or path[0].startswith('__'):
                    raise ValueError('invalid formula root: %s' % _safe_game_module_label(module_name))
                formula = self.formula_path_root(module_name, path)
                for key in path:
                    if not isinstance(formula, (dict, list, tuple)):
                        raise ValueError('formula path is not static data')
                    formula = formula[key]
                if not callable(formula):
                    raise ValueError('formula path does not select a formula')
                return formula
            if '$data_function' in value:
                module_name, name = value['$data_function']
                if not isinstance(name, STRING) or name.startswith('__'):
                    raise ValueError('invalid named formula: %s' % _safe_game_module_label(module_name))
                module = self.ensure_game_data_module(module_name)
                formula = getattr(module, name, None)
                if not callable(formula):
                    raise ValueError('formula does not exist in this build')
                return formula
            if '$space' in value:
                return self.space.id
            if '$entity' in value:
                eid = value['$entity']
                return self.entities[eid].id if eid in self.entities else self.retired_ids[eid]
            if '$avatar' in value:
                return self.local_avatar_ids[value['$avatar']]
            if '$map' in value:
                return {self.decode(k): self.decode(v) for k,v in value['$map']}
            if '$tuple' in value:
                return tuple(self.decode(v) for v in value['$tuple'])
            raise ValueError('unknown encoded data')
        if isinstance(value, list):
            return [self.decode(v) for v in value]
        if isinstance(value, STRING):
            return value.encode('utf8') if sys.version_info[0] == 2 and not isinstance(value, bytes) else value
        return value

    def offline_formula_hint_reference(self, value, module_name):
        hints = OFFLINE_FORMULA_PATH_HINTS.get(module_name)
        if hints is None:
            return None
        try:
            code = getattr(value, 'func_code', getattr(value, '__code__', None))
            entries = hints.get(getattr(code, 'co_firstlineno', None))
            if not entries:
                return None
            import hashlib
            fingerprint = hashlib.sha256(code.co_code).hexdigest()
            entries = [entry for entry in entries if entry[0] == fingerprint]
            if not entries:
                return None
            # Read only the completed native cache; a getter could import or
            # expand a table synchronously on the frame being protected.
            manager_module = sys.modules.get('common_script.HeroDataMgr')
            manager = getattr(manager_module, 'hero_data_manager', None)
            folders = getattr(manager_module, 'HERO_DATA_FOLDER_BY_MODE', None)
            names = getattr(manager_module, 'HERO_DATA_NAME_BY_MODE', None)
            cache_folders = getattr(manager_module, 'DATA_NAME_TO_FOLDER_NAME', None)
            moba = getattr(self, 'moba', None)
            if (not isinstance(folders, dict) or not isinstance(names, dict)
                    or not isinstance(cache_folders, dict) or manager is None
                    or moba is None or not hasattr(moba, 'server_mode')):
                return None
            mode = moba.server_mode
            folder = module_name.split('.')[1]
            cache_name = names.get(mode, 'hero_data')
            if (folders.get(mode, 'heros') != folder
                    or cache_name != 'hero_data' or folder != 'heros'
                    or cache_folders.get(cache_name) != folder):
                return None
            cache = vars(manager).get(cache_name)
            if not isinstance(cache, dict):
                return None
            data = cache.get(int(module_name.rsplit('.h', 1)[1]))
            if not isinstance(data, dict):
                return None
            skills = data.get('skills')
            if not isinstance(skills, dict):
                return None
            for expected, skill, preferred_rank, suffix in entries:
                ranks = skills.get(skill)
                if not isinstance(ranks, (dict, list, tuple)) or len(ranks) > 64:
                    continue
                if isinstance(ranks, dict):
                    keys = sorted(key for key in ranks
                        if isinstance(key, INTEGER) and not isinstance(key, bool))
                else:
                    keys = list(range(len(ranks)))
                if preferred_rank in keys:
                    keys.remove(preferred_rank)
                    keys.insert(0, preferred_rank)
                for rank in keys:
                    path = ['DATA', 'skills', skill, rank] + list(suffix)
                    reference = (module_name, path)
                    # Hint metadata only narrows candidates. Both the loaded
                    # raw module and exact expanded decoder root must select
                    # this callable by identity before a shortcut is accepted.
                    if self.expanded_formula_alias_matches(reference, value):
                        return reference
        except Exception:
            return None
        return None

    def remember_formula_value(self, value):
        try:
            self.formula_values[id(value)] = weakref.ref(value)
        except TypeError:
            self.formula_values.pop(id(value), None)

    def prewarmed_formula_reference(self, value, defining_module):
        entry = self.formula_prewarm_index.get(id(value))
        if entry is not None:
            identity, reference = entry
            if ((identity is None or identity() is value)
                    and self.formula_reference_matches(reference, value)):
                return reference
            self.formula_prewarm_index.pop(id(value), None)
        return None

    def expanded_formula_alias_matches(self, reference, value):
        try:
            module_name, path = reference
            # Limit this shortcut to exact packaged hero skill-rank data.
            # HeroDataCache publishes a cache entry only after skill-rank
            # expansion and shared-hero merging. Read that exact completed
            # cache; never invoke its getter and cause loading/expansion here.
            if (module_name not in GAME_DATA_MODULE_CATALOG
                    or not _FormulaPrewarm.is_hero_module(module_name)
                    or not isinstance(path, list) or not 4 <= len(path) <= 16
                    or path[0] != 'DATA' or path[1] != 'skills'
                    or not isinstance(path[2], INTEGER) or isinstance(path[2], bool)
                    or not isinstance(path[3], INTEGER) or isinstance(path[3], bool)
                    or not self.formula_reference_matches(reference, value)):
                return False
            manager_module = sys.modules.get('common_script.HeroDataMgr')
            manager = getattr(manager_module, 'hero_data_manager', None)
            folders = getattr(manager_module, 'HERO_DATA_FOLDER_BY_MODE', None)
            names = getattr(manager_module, 'HERO_DATA_NAME_BY_MODE', None)
            cache_folders = getattr(manager_module, 'DATA_NAME_TO_FOLDER_NAME', None)
            moba = getattr(self, 'moba', None)
            if (not isinstance(folders, dict) or not isinstance(names, dict)
                    or not isinstance(cache_folders, dict) or manager is None
                    or moba is None or not hasattr(moba, 'server_mode')):
                return False
            mode = moba.server_mode
            folder = module_name.split('.')[1]
            cache_name = names.get(mode, 'hero_data')
            if (folders.get(mode, 'heros') != folder
                    or cache_name not in ('hero_data', 'hero_data_imba', 'hero_data_fire', 'hero_data_33')
                    or cache_folders.get(cache_name) != folder):
                return False
            cache = vars(manager).get(cache_name)
            if not isinstance(cache, dict):
                return False
            data = cache.get(int(module_name.rsplit('.h', 1)[1]))
            if not isinstance(data, dict):
                return False
            formula = {'DATA': data}
            for key in path:
                if not isinstance(formula, (dict, list, tuple)):
                    return False
                formula = formula[key]
            return formula is value
        except Exception:
            return False

    def remember_expanded_formula_alias(self, value, reference):
        if not self.expanded_formula_alias_matches(reference, value):
            return
        cache = self.formula_hero_aliases
        existing = self.expanded_formula_alias_reference(value)
        if existing is not None and existing[0] <= reference[0]:
            return
        try:
            identity = weakref.ref(value)
        except TypeError:
            identity = None
        cache[id(value)] = (identity, reference)

    def expanded_formula_alias_reference(self, value):
        cache = getattr(self, 'formula_hero_aliases', {})
        entry = cache.get(id(value))
        if entry is None:
            return None
        identity, reference = entry
        if ((identity is None or identity() is value)
                and self.expanded_formula_alias_matches(reference, value)):
            return reference
        cache.pop(id(value), None)
        return None

    def formula_module_completed(self, name, module):
        completed = self.formula_completed_modules.get(name)
        if completed is not None:
            if completed is module:
                return True
            self.formula_completed_modules.pop(name, None)
        return False

    def start_formula_prewarm(self):
        if not self.host or self.formula_prewarm_started:
            return
        callback = getattr(self.moba, 'callback', None)
        if not callable(callback):
            return
        self.formula_prewarm_started = True
        self.formula_prewarm = _FormulaPrewarm(self)
        self.formula_prewarm_status.update(active=True, reason=None)
        try:
            callback(1./60, self.formula_prewarm.step)
        except Exception:
            self.formula_prewarm.cancel('schedule_failed', immediate=True)

    @staticmethod
    def formula_reference_matches(reference, value):
        # Apply the same static module/path restrictions as decode, then check
        # the actual callable identity after a module reload or table update.
        try:
            module_name, path = reference
            if not module_name.startswith(('common_data.', 'client_data.')):
                return False
            module = sys.modules.get(module_name)
            if module is None or not isinstance(path, list) or not 1 <= len(path) <= 16:
                return False
            if not isinstance(path[0], STRING):
                return False
            private_prefix = b'__' if isinstance(path[0], bytes) else '__'
            if path[0].startswith(private_prefix):
                return False
            formula = vars(module)
            for key in path:
                if not isinstance(formula, (dict, list, tuple)):
                    return False
                formula = formula[key]
            return formula is value
        except Exception:
            return False

    @staticmethod
    def find_formula_path(module, formula):
        roots = [(name, value) for name, value in vars(module).items()
                 if not name.startswith('__')]
        pending = [iter(reversed(roots))]
        path = []
        depth = 1
        seen = set()
        add_seen = seen.add
        identity_of = id
        is_instance = isinstance
        containers = (dict, tuple, list)
        while pending:
            try:
                key, value = next(pending[-1])
            except StopIteration:
                pending.pop()
                if path:
                    path.pop()
                    depth -= 1
                continue
            if value is formula:
                return path + [key]
            if depth >= 16:
                continue
            identity = identity_of(value)
            if identity in seen:
                continue
            add_seen(identity)
            if len(seen) > 250000:
                raise ValueError('formula data lookup limit')
            if is_instance(value, containers):
                if is_instance(value, dict):
                    children = value.items()
                    if type(children) is not list:
                        children = list(children)
                else:
                    children = list(enumerate(value))
                path.append(key)
                depth += 1
                pending.append(iter(reversed(children)))
        return None

    def emit(self, kind, actor, data):
        if not self.host or self.outcome is not None or self.error:
            return
        if len(self.pending_events) >= 512:
            raise RuntimeError('battle event backlog')
        self.event_seq += 1
        event = dict(seq=self.event_seq, kind=kind, actor=actor, data=data)
        self.pending_events.append(event)
        self.stats[kind] += 1
        self.record_actor(kind, actor)
        if kind == 'outcome':
            self.outcome = event

    def record_actor(self, kind, eid):
        entity = self.entities.get(eid)
        if entity is None:
            return
        label = ('player%d' % eid) if eid in (self.me['id'], self.remote['id']) else type(entity).__name__
        key = label + ':' + kind
        self.event_actors[key] = self.event_actors.get(key, 0) + 1

    def hook(self, cls, name, make):
        original = getattr(cls, name, None)
        if original is None:
            return
        self.restore.append((cls, name, original))
        setattr(cls, name, make(original))

    def command(self, kind, **data):
        if not self.running or self.host or self.outcome:
            return
        if len(self.commands) >= 128:
            self.fail('input queue full')
            return
        self.seq += 1
        data.update(seq=self.seq, kind=kind)
        self.commands.append(data)
        self.publish_now()

    def queue(self, direction):
        if self.commands and self.commands[-1].get('kind') == 'move' and self.commands[-1]['direction'] == direction:
            return
        self.command('move', direction=direction)

    def bind(self):
        if not super(WorldSync, self).bind():
            return False
        self.install_trap_visual_ready_guard()
        self.ids = {entity.id: eid for eid,entity in self.entities.items()}
        if self.host:
            self.install_purchase_authority(self.entities[self.remote['id']])
            self.initialize_remote_player(self.entities[self.remote['id']])
        if not self.host:
            self.moba.combatLocal = False
            self.install_revive_display_guard()
        def create_hook(original):
            def create(space, kind, entity_id, data):
                birth = copy_birth_data(data) if space is self.space else None
                entity = original(space, kind, entity_id, data)
                if space is self.space and entity is not None:
                    self.birth_data[entity.id] = birth
                    self.prepare_entity(entity)
                return entity
            return create
        self.hook(type(self.space), 'create_entity', create_hook)
        self.install_wave_authority()
        for entity in list(self.space.entities.values()):
            self.prepare_entity(entity)
        if self.host:
            for entity in list(self.space.entities.values()):
                self.register(entity)
        self.install_input()
        self.install_finish()
        return True

    def prepare(self, avatar):
        super(WorldSync, self).prepare(avatar)
        if self.host:
            # AI loadout callbacks can run during entity construction, before
            # bind() has the remote object. Gate the shared cache at bootstrap.
            from equipment.EquipmentCache import EquipmentCache
            def make(original):
                def buy(cache, *args, **kwargs):
                    owner = cache.owner
                    remote = (getattr(owner, 'hero_id', None) == self.remote['hero_id']
                              and getattr(owner, 'camp', None) == self.remote['camp'])
                    # Native caches retain weakref.proxy(owner), not owner itself.
                    authorized = (self.purchase_actor is not None and
                                  self.purchase_actor.id == owner.id)
                    if remote and not authorized:
                        return
                    return original(cache, *args, **kwargs)
                return buy
            self.hook(EquipmentCache, 'buy_equipment', make)
        self.start_formula_prewarm()

    def install_revive_display_guard(self):
        from client_data import UIData
        countdown_messages = (UIData.MSG_UPDATE_REVIVE_TIME, UIData.MSG_UPDATE_PORTRAIT_DEATH_CD)
        def guard(original):
            def receive(manager, message, *args, **kwargs):
                if (manager is self.moba.g_ui_mgr and self.running and self.bound
                        and not self.connected and message in countdown_messages):
                    return
                return original(manager, message, *args, **kwargs)
            return receive
        self.hook(type(self.moba.g_ui_mgr), 'receive_msg', guard)

    @staticmethod
    def initialize_remote_player(entity):
        # The native PlayerHero hook initializes local wallets only. This human
        # is represented by AIHero on the authority and needs the same start.
        if getattr(entity, '_world_human_initialized', False):
            return
        entity._world_human_initialized = True
        if not getattr(entity, '_local_starting_gold_checked', False):
            entity._local_starting_gold_checked = True
            if entity.gold == 0 and entity.total_gold == 0:
                entity.gold = entity.total_gold = 300
                entity.gold_by_source['init'] = entity.gold_by_source.get('init', 0) + 300
        for button, values in list(entity.sk_mgr.skill_btns.items()):
            if entity.level == 1 and values[0] > 0 and button in (7,8,9,12):
                entity.sk_mgr.set_skill_btn_level(button, 0)

    def install_purchase_authority(self, remote):
        def make(original):
            def buy(cache, *args, **kwargs):
                if cache is remote.equipment_cache and self.purchase_actor is not remote:
                    return
                return original(cache, *args, **kwargs)
            return buy
        self.hook(type(remote.equipment_cache), 'buy_equipment', make)

    def install_wave_authority(self):
        # Monster.do_die calls the local wave controller even in online mode.
        # Replicated soldiers do not belong to its single-player spawn queues.
        if self.host:
            return
        def host_only(original):
            def call(space, *args, **kwargs):
                if space is self.space:
                    return
                return original(space, *args, **kwargs)
            return call
        for name in ('update_soldier_info', 'on_wild_monster_dead'):
            self.hook(type(self.space), name, host_only)

    def install_trap_visual_ready_guard(self):
        if self.host:
            self.trap_visual_ready_guard['state'] = 'host_unchanged'
            return False
        if self.trap_visual_ready_guard['state'] == 'installed':
            return True
        candidates, seen = [], set()
        named_classes = 0
        # Entity scripts are registered by the native entity loader. Their
        # filesystem path is not an import namespace. Inspect only already
        # loaded modules' plain dictionaries; never guess or import a package.
        for name, module in list(sys.modules.items()):
            namespace = getattr(module, '__dict__', None)
            if not isinstance(namespace, dict):
                continue
            cls = namespace.get('Trap')
            if cls is None or id(cls) in seen:
                continue
            seen.add(id(cls))
            if getattr(cls, '__name__', None) != 'Trap':
                continue
            named_classes += 1
            before = getattr(cls, 'create_birth_sfx', None)
            replacement = self.trap_visual_ready_hook(before)
            if replacement is not before:
                candidates.append((name, cls, before, replacement))
        if len(candidates) != 1:
            self.trap_visual_ready_guard['state'] = ('ambiguous_loaded_classes' if candidates
                else ('native_shape_mismatch' if named_classes else 'native_class_not_loaded'))
            return False
        name, cls, before, replacement = candidates[0]
        self.restore.append((cls, 'create_birth_sfx', before))
        setattr(cls, 'create_birth_sfx', replacement)
        self.trap_visual_ready_guard.update(state='installed', resolved_module=_safe_game_module_label(name))
        return True

    def trap_visual_ready_hook(self, original):
        function = getattr(original, 'im_func', getattr(original, '__func__', original))
        code = getattr(function, 'func_code', getattr(function, '__code__', None))
        native_globals = getattr(function, 'func_globals', getattr(function, '__globals__', None))
        defaults = getattr(function, 'func_defaults', getattr(function, '__defaults__', None))
        closure = getattr(function, 'func_closure', getattr(function, '__closure__', None))
        try:
            valid = (code is not None and native_globals is not None
                     and defaults is None and closure is None
                     and native_globals.get('moba') is self.moba
                     and _trap_visual_code_fingerprint(code) == TRAP_VISUAL_CODE_FINGERPRINT)
        except Exception as error:
            self.trap_visual_ready_guard['state'] = 'fingerprint_unavailable:' + type(error).__name__
            return original
        if not valid:
            self.trap_visual_ready_guard['state'] = 'native_shape_mismatch'
            return original
        from types import FunctionType
        self.trap_visual_ready_guard['state'] = 'installed'
        def create_birth_sfx(trap, *args, **kwargs):
            if self.host or not self.running or trap.space is not self.space:
                return original(trap, *args, **kwargs)
            isolated = dict(native_globals)
            isolated['moba'] = _TrapVisualMoba(self.moba, self, trap)
            clone = FunctionType(code, isolated, function.__name__, defaults, closure)
            return clone(trap, *args, **kwargs)
        return create_birth_sfx

    def register(self, entity):
        if getattr(entity, 'is_pool_prepare', False):
            return 0
        if entity.id in self.ids:
            return self.ids[entity.id]
        kind = type(entity).__name__
        if kind not in KINDS:
            return 0
        eid = self.next_id
        self.next_id += 1
        if eid > 65535:
            raise RuntimeError('battle entity identity limit')
        self.ids[entity.id] = eid
        self.entities[eid] = entity
        pos = entity.vectorPosition
        data = copy_birth_data(self.birth_data.get(entity.id, dict(hero_id=entity.hero_id,
            model_id=getattr(entity, 'model_id', entity.hero_id), camp=entity.camp,
            position=[pos.x, pos.y, pos.z], direction=entity.yaw,
            spaceid=self.space.id, spacecamp=entity.camp,
            # Live .data is mutated by scripts and can hold entity callbacks.
            # Replicas need creation metadata, not the host's runtime objects.
            mdata={}, road=getattr(entity, 'road', 1))))
        # Wave/pool callers assign the final team and spawn transform after
        # create_entity returns. Use the settled live values, not the old pool
        # construction dictionary.
        data.update(hero_id=entity.hero_id, camp=entity.camp, spacecamp=entity.camp,
            position=[pos.x, pos.y, pos.z], direction=entity.yaw)
        for key in ('host_id', 'summon_id', 'summon_lv', 'level', 'pool_type', 'fashion_id', 'dye_id'):
            value = getattr(entity, key, None)
            if value is not None and isinstance(value, (bool, float) + INTEGER + STRING):
                data[key] = value
        self.emit('spawn', eid, dict(kind=kind, content=self.encode(data)))
        return eid

    def prepare_entity(self, entity):
        if self.host:
            warm = self.formula_prewarm
            if warm is not None:
                hero_id = getattr(entity, 'hero_id', None)
                if isinstance(hero_id, INTEGER) and not isinstance(hero_id, bool):
                    # This entity's native table has already been loaded. Queue
                    # its defining paths before first skills/volumes are sent.
                    for folder in ('heros', 'heroes_imba', 'heroes_fire', 'heroes_33'):
                        warm.request_module('common_data.%s.h%05d' % (folder, hero_id), urgent=True)
        cls = type(entity)
        if cls.__name__ not in KINDS:
            return
        if not self.host or entity is self.entities.get(self.remote['id']):
            if hasattr(entity, 'stop_ai'):
                entity.stop_ai()
        if cls in self.hooked_classes:
            return
        self.hooked_classes.add(cls)
        def birth_hook(original):
            def initialize(entity, data, *args, **kwargs):
                self.birth_data[entity.id] = copy_birth_data(data)
                return original(entity, data, *args, **kwargs)
            return initialize
        for name in ('init_from_dict', 'pool_init_from_dict'):
            self.hook(cls, name, birth_hook)
        def start_ai_hook(original):
            def start_ai(entity, *args, **kwargs):
                if entity.space is self.space and (not self.host or entity is self.entities.get(self.remote['id'])):
                    return
                return original(entity, *args, **kwargs)
            return start_ai
        self.hook(cls, 'start_ai', start_ai_hook)
        for name in ('ai_upgrade_level', 'ai_buy_equipment'):
            self.hook(cls, name, start_ai_hook)
        for method, kind in (('death_logic', 'death'), ('revive', 'revive')):
            self.hook(cls, method, self.lifecycle_hook(kind))
        for kind, method in STATE_METHODS.items():
            self.hook(cls, method, self.lifecycle_hook(kind))
        self.hook(cls, 'prepare_attack', self.passive_prepare_hook)
        def attack_hook(original):
            def attack(entity, skill, target, extra):
                if entity.space is self.space:
                    if not self.host and self.replaying != 'skill':
                        return
                    token = ('skill', entity.id)
                    if self.host and token not in self.invoking:
                        self.invoking.add(token)
                        try:
                            actor = self.register(entity)
                            if actor:
                                self.emit('skill', actor, dict(skill=skill, target=self.encode(target), extra=self.encode(extra)))
                            return original(entity, skill, target, extra)
                        except Exception as error:
                            self.fail('host skill: ' + type(error).__name__ + ': ' + str(error))
                            raise
                        finally:
                            self.invoking.remove(token)
                return original(entity, skill, target, extra)
            return attack
        self.hook(cls, '_do_attack', attack_hook)
        def volume_hook(original):
            def volume(entity, *args, **kwargs):
                if entity.space is self.space:
                    if not self.host and self.replaying != 'volume':
                        return
                    token = ('volume', entity.id)
                    if self.host and token not in self.invoking:
                        self.invoking.add(token)
                        try:
                            actor = self.register(entity)
                            packed = dict(args=self.encode(args), kwargs=self.encode(kwargs))
                            from atk_vol import AtkVolPack
                            info = args[0][AtkVolPack.atk_event_info]
                            if info and info.get('is_force_sync'):
                                self.volume_diagnostics['force_sync'] += 1
                            result = original(entity, *args, **kwargs)
                            self.volume_diagnostics['created' if result is not None else 'suppressed'] += 1
                            if actor and result is not None:
                                self.emit('volume', actor, packed)
                            return result
                        except Exception as error:
                            self.fail('host volume: ' + type(error).__name__ + ': ' + str(error))
                            raise
                        finally:
                            self.invoking.remove(token)
                return original(entity, *args, **kwargs)
            return volume
        self.hook(cls, 'create_attack_volume', volume_hook)

    def passive_prepare_hook(self, original):
        def prepare_attack(entity, *args, **kwargs):
            if (not self.host and entity.space is self.space
                    and self.replaying not in ('skill', 'volume')):
                # Native signature is (skill_id, is_passive_skill, ...).
                # Only suppress the guest's non-authoritative passive timer.
                # Active inputs, local/summoned actors and replay retain their
                # original behavior and exceptions. Do not catch ValueError.
                passive = args[1] if len(args) > 1 else kwargs.get('is_passive_skill', False)
                player = self.moba.player
                if (passive and entity is not player and not entity.is_player
                        and not getattr(entity, 'IsSummon', False)
                        and not self.moba.combatOffline
                        and entity not in player.summons):
                    return
            return original(entity, *args, **kwargs)
        return prepare_attack

    def lifecycle_hook(self, kind):
        def make(original):
            def call(entity, *args, **kwargs):
                token = (kind, entity.id)
                if entity.space is not self.space or token in self.invoking:
                    return original(entity, *args, **kwargs)
                if not self.host and self.replaying != kind:
                    return
                self.invoking.add(token)
                try:
                    if self.host:
                        # Construction/pool callers have not settled identity
                        # or ownership yet. The first state seed captures those
                        # initial effects after registration and model loading.
                        actor = self.ids.get(entity.id, 0) if kind in STATE_METHODS else self.register(entity)
                        if kind in STATE_METHODS and actor not in self.seeded_states:
                            actor = 0
                        if actor:
                            self.emit(kind, actor, dict(args=self.encode(args), kwargs=self.encode(kwargs)))
                    return original(entity, *args, **kwargs)
                except Exception as error:
                    self.fail('lifecycle: ' + type(error).__name__ + ': ' + str(error))
                    raise
                finally:
                    self.invoking.remove(token)
            return call
        return make

    def install_input(self):
        if self.host:
            return
        player = self.moba.player
        original = player.server
        sync = self
        class Inputs(object):
            def buy_equipment(self, item):
                sync.command('buy', item=int(item))
            def request_add_awaken(self, key):
                sync.command('awaken', key=int(key))
            def request_skill(self, button, params):
                skill, target_info = params[0], params[1]
                target, vector, aim = target_info[:3]
                if target and target not in sync.ids:
                    sync.stats['rejected_input'] += 1
                    return
                sync.command('skill', slot=button if button is not None else -1,
                    skill=skill, target=sync.ids.get(target, 0),
                    vector=sync.coordinates(vector), aim=sync.coordinates(aim))
            def __getattr__(self, name):
                return getattr(original, name)
        self.restore.append((player, 'server', original))
        player.server = Inputs()
        def upgrade_hook(original):
            def upgrade(entity, button):
                if entity is player:
                    if isinstance(button, STRING):
                        from common_script.consts import const_sk_mgr
                        button = const_sk_mgr.button_key_mapping.get(button)
                    if button is not None:
                        sync.command('upgrade', slot=button)
                    return False
                return original(entity, button)
            return upgrade
        self.hook(type(player), 'upgrade_skill_btn', upgrade_hook)

    @staticmethod
    def coordinates(value):
        if not value:
            return [0,0,0]
        if all(hasattr(value, k) for k in ('x', 'y', 'z')):
            return [float(value.x), float(value.y), float(value.z)]
        return list(value)

    def install_finish(self):
        def finish_hook(original):
            def finish(player, winner, result):
                if player is self.moba.player:
                    if self.host:
                        if self.outcome:
                            return
                        self.emit('outcome', self.me['id'], dict(winner=winner, result=self.encode(result)))
                    elif self.replaying != 'outcome':
                        return
                return original(player, winner, result)
            return finish
        self.hook(type(self.moba.player), 'pre_battle_finish', finish_hook)
        if not self.host:
            # Prevent map triggers from calculating a second local result before
            # the authoritative base destruction/outcome arrives.
            def local_finish_hook(original):
                return lambda avatar,*args,**kwargs: None if avatar is self.avatar else original(avatar,*args,**kwargs)
            self.hook(type(self.avatar), 'local_battle_finish', local_finish_hook)

    def read_snapshot(self):
        if self.outcome and self.last_frame:
            return self.last_frame
        for entity in list(self.space.entities.values()):
            self.prepare_entity(entity)
            self.register(entity)
        for eid, entity in list(self.entities.items()):
            if eid not in self.seeded_states and getattr(entity, '_model_ready', False):
                self.emit('state_seed', eid, self.encode(self.state_descriptors(entity)))
                self.seeded_states.add(eid)
        active_ids = {e.id for e in self.space.entities.values() if not getattr(e, 'is_pool_prepare', False)}
        for eid, entity in list(self.entities.items()):
            if entity.id not in active_ids:
                self.emit('despawn', eid, None)
                self.retired_ids[eid] = entity.id
                self.retired_by_native[entity.id] = eid
                self.ids.pop(entity.id, None)
                del self.entities[eid]
        frame = super(WorldSync, self).read_snapshot()
        for data in frame['entities']:
            entity = self.entities[data['id']]
            if type(entity).__name__ == 'Monster' and entity.mhp > 0:
                data['mhp'] = entity.mhp
            properties = {}
            for key in PROPERTIES:
                value = getattr(entity, key, None)
                if value is not None and not callable(value) and isinstance(value, (bool, float) + INTEGER + STRING):
                    properties[key] = value
            data['properties'] = self.encode(properties)
            data['combat_states'] = self.encode(self.state_descriptors(entity))
            if getattr(entity, 'IsHero', False):
                data['skills'] = {str(button): values[0] for button, values in entity.sk_mgr.skill_btns.items()}
                data['equipment'] = list(entity.equipment_cache.get_current_equipment_list())
                data['awakens'] = list(entity.sk_awaken_mgr.curr_awakens)
        self.last_frame = frame
        frame['event_seq'] = self.event_seq
        return frame

    @staticmethod
    def state_descriptors(entity):
        result = []
        cache = getattr(entity, 'state_cache', None)
        for state in getattr(cache, 'combat_states', {}).values():
            remaining = state.get_rest_time()
            if remaining < 0:
                continue
            result.append((state.st_no, state.st_lvl, state.duration,
                remaining, state.atk_id, state.tgt_id))
        return result

    def build_payload(self):
        payload = super(WorldSync, self).build_payload()
        if self.host:
            payload['events'] = self.pending_events[:64]
        else:
            # Prefetch ahead of native replay; ack_event still advances only
            # after each event succeeds under the existing per-frame budget.
            payload['event_window'] = 64
            payload['ack_event'] = self.event_ack
        return payload

    def apply_event(self, event):
        kind, eid, data = event['kind'], event['actor'], event['data']
        if kind in ('skill', 'volume', 'death', 'revive', 'state_seed') or kind in STATE_METHODS:
            entity = self.entities.get(eid)
            if entity is None:
                raise RuntimeError('event actor was not spawned')
            # Asset loading is asynchronous. Retain the event unacknowledged;
            # never invoke animation/volume methods on a half-created entity.
            if not getattr(entity, '_model_ready', False) or getattr(entity, 'behavior', None) is None:
                self.waiting_event = dict(seq=event['seq'], kind=kind, actor=eid,
                    hero_id=entity.hero_id, entity_kind=type(entity).__name__)
                return False
        self.waiting_event = None
        self.replaying = kind
        try:
            if kind == 'spawn':
                if data['kind'] not in KINDS:
                    raise ValueError('unknown entity kind')
                content = self.decode(data['content'])
                # Native data dictionaries use byte keys under Python 2.
                pos = content.get('position', [0,0,0])
                candidates = [e for e in self.space.entities.values() if e.id not in self.ids
                    and type(e).__name__ == data['kind'] and getattr(e,'hero_id',0) == content.get('hero_id')
                    and getattr(e,'camp',0) == content.get('camp')]
                candidates.sort(key=lambda e: (e.vectorPosition.x-pos[0])**2+(e.vectorPosition.z-pos[2])**2)
                entity = candidates[0] if candidates and (candidates[0].vectorPosition.x-pos[0])**2+(candidates[0].vectorPosition.z-pos[2])**2 < 16 else None
                if entity is None:
                    from common.IdManager import IdManager
                    # This build's online initializer deliberately ignores the
                    # local hero_id/model dictionary. Use its local construction
                    # path only for this synchronous call, then restore guest
                    # authority flags before the next engine tick.
                    offline = self.moba.combatOffline
                    self.moba.combatOffline = True
                    try:
                        entity = self.space.create_entity(data['kind'].encode('ascii'), IdManager.genid(), content)
                    finally:
                        self.moba.combatOffline = offline
                if entity is None:
                    raise RuntimeError('replicated entity creation failed')
                self.entities[eid] = entity
                self.ids[entity.id] = eid
                self.prepare_entity(entity)
            elif kind == 'despawn':
                self.record_actor(kind, eid)
                entity = self.entities.pop(eid, None)
                if entity:
                    self.retired_ids[eid] = entity.id
                    self.retired_by_native[entity.id] = eid
                    self.ids.pop(entity.id, None)
                    entity.destroy()
            elif kind == 'skill':
                self.entities[eid]._do_attack(data['skill'], self.decode(data['target']), self.decode(data['extra']))
            elif kind == 'volume':
                result = self.entities[eid].create_attack_volume(*self.decode(data['args']), **self.decode(data['kwargs']))
                self.volume_diagnostics['created' if result is not None else 'suppressed'] += 1
            elif kind == 'death':
                self.entities[eid].death_logic(*self.decode(data['args']), **self.decode(data['kwargs']))
            elif kind == 'revive':
                self.entities[eid].revive(*self.decode(data['args']), **self.decode(data['kwargs']))
            elif kind in STATE_METHODS:
                getattr(self.entities[eid], STATE_METHODS[kind])(*self.decode(data['args']), **self.decode(data['kwargs']))
            elif kind == 'state_seed':
                entity = self.entities[eid]
                missing = [s for s in self.decode(data)
                    if not entity.state_cache.has_state(s[0], s[1], s[4], s[5])]
                if missing:
                    entity.apply_buffs(missing)
            elif kind == 'outcome':
                self.outcome = event
                # Combat authority is finished. Use the existing local result UI;
                # its online branch otherwise reconnects to the original gateway.
                self.moba.combatOffline = True
                self.moba.combatLocal = True
                self.moba.player.pre_battle_finish(data['winner'], self.decode(data['result']))
            self.stats[kind] += 1
            if kind != 'despawn':
                self.record_actor(kind, eid)
        finally:
            self.replaying = None
        return True

    def apply(self, response):
        self.connected = response['control_sync_connected']
        if self.outcome and response.get('status') == 'completed':
            self.completed = True
            self.cancel_guest_events(clear=True)
            self.running = False
            self.connected = False
            self.report_status()
            return
        if response['status'] == 'aborted':
            self.fail('peer disconnected')
            return
        if self.host:
            self.pending_events = [e for e in self.pending_events if e['seq'] > response['received_event']]
            if self.outcome:
                return
            remote = self.entities[self.remote['id']]
            if not self.connected:
                self.halt_remote()
                return
            for command in response['commands']:
                if command['seq'] <= self.ack:
                    continue
                kind = command['kind']
                if kind == 'move':
                    from common_data import GameControllerData as GD
                    dx, _, dz = command['direction']
                    yaw = math.atan2(dx, dz) if dx or dz else GD.YAW_STOP_FLAG
                    remote.hero_update_pos(remote.position[0], yaw, remote.position[2], yaw)
                    remote.update_move()
                elif kind == 'skill':
                    skill, button = command['skill'], command['slot']
                    allowed = remote.input_mgr.get_skill_on_btn(button) if button >= 0 else []
                    if skill not in allowed:
                        self.stats['rejected_input'] += 1
                    else:
                        target = self.entities.get(command['target'])
                        target_info = (target.id if target else '', command['vector'], command['aim'], remote.position, remote.yaw)
                        remote.request_skill(button, [skill, target_info, remote.compress_atk_info({}), True])
                elif kind == 'upgrade':
                    remote.upgrade_skill_btn(command['slot'])
                elif kind == 'buy':
                    self.purchase_actor = remote
                    try:
                        remote.buy_equipment(command['item'])
                    finally:
                        self.purchase_actor = None
                elif kind == 'awaken':
                    remote.request_add_awaken(command['key'])
                else:
                    self.stats['rejected_input'] += 1
                self.ack = command['seq']
        else:
            self.commands = [c for c in self.commands if c['seq'] > response['acked_input']]
            self.merge_guest_response(response)

    def sync_clock(self, game_time):
        clock = self.moba.time
        self.space.start_time = clock.time - getattr(clock, 'total_paused_time', 0) - game_time
        self.space.game_time = game_time
        clock.game_time = game_time

    def apply_loadout(self, entity, data):
        # Always inspect the real native cache: reliable events, construction
        # callbacks, or a rejected application may have changed it. Identical
        # ordered lists are the common case; avoid two Counter instances and a
        # set union there without trusting the previous incoming snapshot.
        current_items = list(entity.equipment_cache.get_current_equipment_list())
        desired_items = data['equipment']
        if current_items != desired_items:
            from collections import Counter
            current = Counter(x for x in current_items if x)
            desired = Counter(x for x in desired_items if x)
            dirty = {key: desired.get(key, 0) for key in set(current) | set(desired)
                     if current.get(key, 0) != desired.get(key, 0)}
            if dirty:
                entity.apply_equip_num(dirty)
        awakens = data.get('awakens', [])
        if list(entity.sk_awaken_mgr.curr_awakens) != awakens:
            entity.sk_awaken_mgr.apply_skill_awakens(awakens)

    def reconcile_states(self, entity, states):
        # Repair bootstrap differences between PlayerHero and AIHero, and
        # client-side expiry drift. Damage decisions still execute only on host.
        desired = {(s[0], s[4], s[5]): s for s in states}
        current = {(s.st_no, s.atk_id, s.tgt_id): s
                   for s in entity.state_cache.combat_states.values()}
        for key, state in current.items():
            if key not in desired or desired[key][1] != state.st_lvl:
                entity.state_cache.remove_state(state.st_no, state.st_lvl,
                    atk_id=state.atk_id, tgt_id=state.tgt_id, force=True)
        missing = [s for key,s in desired.items()
                   if key not in current or current[key].st_lvl != s[1]]
        if missing:
            entity.apply_buffs(missing)

    def stop(self):
        self.cancel_guest_events(clear=True)
        if self.formula_prewarm is not None:
            self.formula_prewarm.cancel('stopped')
        super(WorldSync, self).stop()
        self.moba.combatLocal = self.original_local

    def halt_remote(self):
        if not self.outcome:
            super(WorldSync, self).halt_remote()

    def fail(self, message):
        self.cancel_guest_events(clear=True)
        if self.error:
            return
        if self.formula_prewarm is not None:
            self.formula_prewarm.cancel('stopped')
        import traceback
        with open(DOCS + '/local_world_sync_error.txt', 'wb') as stream:
            stream.write(message + '\n' + traceback.format_exc())
        super(WorldSync, self).fail(message)

    def write_status(self):
        super(WorldSync, self).write_status()
        import json
        with open(DOCS + '/local_world_sync_status.json', 'wb') as stream:
            stream.write(json.dumps(dict(adapter=self.adapter_name, connected=self.connected,
                match_id=self.config['match_id'],
                event_seq=self.event_seq, applied_event=self.event_ack, queued_events=len(self.pending_events),
                entity_count=len(self.entities), tick=self.tick, applied_tick=self.last_tick,
                waiting_event=self.waiting_event,
                replay_backlog=len(self.guest_events),
                replay_frame_stats=dict(self.guest_event_stats),
                volume_diagnostics=self.volume_diagnostics,
                formula_lazy_modules=list(getattr(self, "formula_lazy_modules", ()))[:64],
                formula_prewarm_status=dict(self.formula_prewarm_status),
                trap_visual_ready_guard=dict(self.trap_visual_ready_guard),
                event_actors=self.event_actors,
                outcome=bool(self.outcome), completed=self.completed,
                winner=self.outcome['data']['winner'] if self.outcome else None,
                stats=self.stats, network=dict(self.network), error=self.error, battle_connected=False)))
        if self.bound and not self.outcome:
            self.write_witness()

    def write_witness(self):
        """Read-only evidence for controlled two-device tests; no account secrets."""
        import json
        entities = []
        for eid, entity in self.entities.items():
            # A corpse may release its native transform between the last
            # snapshot and this lower-frequency diagnostic sample.
            try:
                pos = entity.vectorPosition
            except (AttributeError, ReferenceError):
                continue
            entities.append(dict(id=eid, kind=type(entity).__name__, hero_id=entity.hero_id,
                camp=entity.camp, hp=getattr(entity, 'hp', None), dead=getattr(entity, 'isDead', None),
                kda=[getattr(entity,k,0) for k in ('kill','dead','assist')],
                owner=self.ids.get(getattr(entity, 'host_id', ''), 0),
                states=len(getattr(getattr(entity, 'state_cache', None), 'combat_states', {})),
                position=[pos.x, pos.y, pos.z], ready=bool(getattr(entity, 'ready', False))))
        with open(DOCS + '/local_world_sync_witness.json', 'wb') as stream:
            stream.write(json.dumps(dict(tick=self.tick, applied_tick=self.last_tick,
                game_time=self.space.game_time, entities=entities)))

    def apply_guest_snapshot(self, frame):
        if self.outcome or not frame or frame['tick'] <= self.last_tick:
            return
        if frame.get('event_seq', 0) > self.event_ack:
            return
        if any(e['id'] not in self.entities for e in frame['entities']):
            return # The spawn is in the next reliable event batch.
        if 'game_time' in frame:
            self.sync_clock(frame['game_time'])
        import math3d
        for data in frame['entities']:
            entity = self.entities[data['id']]
            if (entity.hero_id, entity.camp) != (data['hero_id'], data['camp']):
                raise RuntimeError('world identity mismatch id=%d kind=%s local=%r host=%r' %
                    (data['id'], type(entity).__name__, (entity.hero_id, entity.camp), (data['hero_id'], data['camp'])))
            self.receive_position(entity, data)
            properties = self.decode(data.get('properties', {'$map': []}))
            if any(key not in PROPERTIES for key in properties):
                raise ValueError('unknown state property')
            if 'level' in properties and getattr(entity, 'level', None) != properties['level']:
                entity.level = properties['level']
            if 'combat_states' in data and getattr(entity, '_model_ready', False):
                self.reconcile_states(entity, self.decode(data['combat_states']))
            if 'mhp' in data and getattr(entity, '_model_ready', False) and entity.mhp != data['mhp']:
                entity.mhp = data['mhp']
            # Apply level first so maximum HP/MP and UI caches are updated
            # before authoritative HP is assigned. __property_all__ is not
            # a name dictionary in this engine build.
            for key in PROPERTIES:
                if key in properties:
                    if getattr(entity, key, None) != properties[key]:
                        setattr(entity, key, properties[key])
            if 'equipment' in data:
                self.apply_loadout(entity, data)
                # Native equipment updates can alter maximum HP/MP.
                # Inspect the live value after loadout callbacks. Repeating
                # an unchanged native setter can still trigger engine/UI callbacks.
                for key in ('hp', 'mp'):
                    if key in properties and getattr(entity, key, None) != properties[key]:
                        setattr(entity, key, properties[key])
            for button, level in data.get('skills', {}).items():
                button = int(button)
                if button in entity.sk_mgr.skill_btns and entity.sk_mgr.skill_btns[button][0] != level:
                    entity.sk_mgr.set_skill_btn_level(button, level)
                    entity.sk_mgr.check_skill_upgrade()
        self.last_tick = frame['tick']


    def cancel_guest_events(self, clear=False):
        # The frame API unregisters a callback once it returns False. Invalidate
        # its identity now so an old callback cannot process a later session.
        self.guest_event_token = None
        if clear:
            self.guest_event_frame = None
            getattr(self, 'guest_events', {}).clear()
            self.guest_snapshot = None
            self.waiting_event = None


    def guest_events_valid(self):
        return bool(not self.host and self.running and self.bound
            and self.connected and not self.error and not self.outcome
            and not self.completed
            and getattr(self.moba, '_local_hero_sync', self) is self)


    def tick_guest_events(self, token):
        if token is not self.guest_event_token:
            return False
        if not self.guest_events_valid():
            self.cancel_guest_events()
            return False
        clock = getattr(time, 'monotonic', time.time)
        started = clock()
        count = 0
        processed_frame = False
        try:
            import game3d
            frame_number = game3d.get_frame_count()
            if frame_number is None:
                raise RuntimeError('native battle event frame counter unavailable')
            if frame_number == self.guest_event_frame:
                return True
            self.guest_event_frame = frame_number
            processed_frame = True
            # Native replay calls are atomic. Guarantee progress, then yield at
            # 4 ms. The event ceiling also bounds low-resolution clocks.
            while count < 16 and self.guest_events:
                seq = self.event_ack + 1
                event = self.guest_events.get(seq)
                if event is None:
                    raise RuntimeError('battle event sequence gap')
                event_started = clock()
                if not self.apply_event(event):
                    break
                if token is not self.guest_event_token:
                    # A native outcome/UI callback may stop the session while
                    # replay is on the stack and clear this event dictionary.
                    return False
                event_ms = max(0.0, clock()-event_started)*1000.0
                self.guest_event_stats['max_event_ms'] = max(
                    self.guest_event_stats['max_event_ms'], event_ms)
                # Never acknowledge a model-blocked or failed native replay.
                self.event_ack = seq
                del self.guest_events[seq]
                count += 1
                self.next_send = 0
                if self.outcome or clock()-started >= .004:
                    if self.guest_events:
                        self.guest_event_stats['budget_yields'] += 1
                    break
            pending = self.guest_snapshot
            # A single native replay may consume more than the full budget.
            # Do not append snapshot work to that already expensive frame.
            if (pending is not None and not self.outcome
                    and clock()-started < .004):
                snapshot_started = clock()
                tick_before = self.last_tick
                self.apply_guest_snapshot(pending)
                snapshot_ms = max(0.0, clock()-snapshot_started)*1000.0
                self.guest_event_stats['max_snapshot_ms'] = max(
                    self.guest_event_stats['max_snapshot_ms'], snapshot_ms)
                if self.last_tick != tick_before:
                    self.guest_event_stats['snapshots'] += 1
                if pending['tick'] <= self.last_tick and self.guest_snapshot is pending:
                    self.guest_snapshot = None
        except Exception as error:
            self.cancel_guest_events(clear=True)
            self.fail(type(error).__name__ + ': ' + str(error))
            return False
        finally:
            if processed_frame:
                elapsed = max(0.0, clock()-started)*1000.0
                stats = self.guest_event_stats
                stats['frames'] += 1
                stats['events'] += count
                stats['last_step_ms'] = elapsed
                stats['max_step_ms'] = max(stats['max_step_ms'], elapsed)
        if not self.guest_events_valid() or not (self.guest_events or self.guest_snapshot):
            self.cancel_guest_events()
            return False
        return True


    def start_guest_events(self):
        if self.guest_event_token is not None:
            return
        if not self.guest_events_valid() or not (self.guest_events or self.guest_snapshot):
            return
        import game_frame
        import game3d
        if not callable(game3d.get_frame_count):
            raise RuntimeError('native battle event frame counter unavailable')
        token = object()
        self.guest_event_token = token
        try:
            game_frame.schedule_on_this_frame(
                lambda dt: self.tick_guest_events(token), ignore_speed=True)
        except Exception:
            self.cancel_guest_events()
            raise


    def merge_guest_response(self, response):
        # Preserve partially drained batches across server retransmission.
        merged = dict(self.guest_events)
        for event in response.get('events', []):
            seq = event['seq']
            if not isinstance(seq, INTEGER) or isinstance(seq, bool) or seq <= 0:
                raise ValueError('invalid battle event sequence')
            if seq <= self.event_ack:
                continue
            previous = merged.get(seq)
            if previous is not None and previous != event:
                raise RuntimeError('conflicting battle event sequence')
            merged[seq] = event
            if len(merged) > 512:
                raise RuntimeError('battle reliable event backlog exceeded')
        if merged and min(merged) != self.event_ack + 1:
            raise RuntimeError('battle event sequence gap')
        self.guest_events = merged
        frame = response.get('snapshot')
        if frame and frame['tick'] > self.last_tick:
            pending = self.guest_snapshot
            if pending is None or frame['tick'] > pending['tick']:
                self.guest_snapshot = frame
        if not self.connected:
            self.cancel_guest_events()
        else:
            self.start_guest_events()

