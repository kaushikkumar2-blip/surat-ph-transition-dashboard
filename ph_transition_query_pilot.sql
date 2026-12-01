-- NL SC seller PH transition Pre/Post (Spark) | pilot n=80 sellers by DRR
WITH tm AS (
    SELECT city, seller_id, old_ph, new_ph, wave, transition_date
    FROM (
        SELECT * FROM VALUES
        ('SURAT', 'CMD_33c14e5925bf52291535d743577dfdec', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('NAVSARI', 'GOK_ae7a8a5a352316674753f0b9c49f78bc', 'Hub 3', 'Hub 3', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CMD_d1e0f99907b17abcf7381f85a4502586', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'KKR_8f84e8bb7330fbc7ccb51f6e6b38e5bb', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_878af1f4c3f897fee8bb95c46e5fe104', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_a482f38ff53bdee63c37d13e6dee2dc7', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SOY_4637c49fee6b28d1ec65b4fda16733d4', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_b17ee22978848c509ab82eb3f93a4448', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CDM_a011c3d24da310af5b445c32d91d8149', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SRS_29e75709edba7f0c6fcece616c67355b', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_776a6b4eb4b0ed0bd99835ccb498d8da', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_ef68dc83afd145cac5f6e887c233a700', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CMD_65b0de40389b4bc84b834466c667314e', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_1a77ab9402ee30de4d280d639ed753f6', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_a4999ee6976c262839b77fadd2c4bb8e', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_7cdbc96e4ab9bf5c00b45e64de85bd3d', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_814babdb6fb180b68872beca70584c32', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CMD_30b329518bf7f7f2d0ef0961c0cd1dd3', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SOY_5739edd3c8c67a1328032c60a9736873', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SMV_73b2e10a96e0b5ef7c51af0dfece5dfa', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NAP_9c5318d2681f26ff98d6ff5c413efa61', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_519fcaced8b40fb473a96af9f7b88df4', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SDL_efd101c40d881d5a2b8b0285ac70da47', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_70f0c4ec77ad2292a78f348637dbd14d', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DAX_776a6b4eb4b0ed0bd99835ccb498d8da', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_3311a06d93634f53ed168c25c2e38aa4', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_46ea420f2d79f49be34af131e725fd0b', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'ZFM_0b956725fc0b7b5c9e3ace7a5c9e23c2', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'FCY_a6d863b85dcf58a43446ab228f78aa91', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_91f416ce30961f796fdd97aa0c1db348', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_c86c6e0a3504eebae0dd7c06ddba5d21', 'Hub 1', 'Hub 1', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_c079446f7d5a142dfd78f683b4b5f7d4', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SRB_cbc734afce92cf554d8e66fb9eda580e', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NAP_783d5ba810bb8e5d3a123176dc5db281', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NKF_0f9e3ec357dc3f41ed61a60152e1b753', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DAX_7cdbc96e4ab9bf5c00b45e64de85bd3d', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CMD_247dc978736b9bd0a9c6e4a9bdd17eab', 'Hub 1', 'Hub 1', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LMR_bdd04a73ff91a5e91e937fb8525b474c', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SOY_0727d5b834481b49a082aa2b52c65719', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'ILQ_678efee2f5ffb39f8754f4d5534d82be', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'BZW_a82484bb7c8c50b61957a85c35f282f6', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_23f2ed1a029286b6448e08fea98945ee', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'DSA_a7d5d06e64eb9f5c69cd8ea438ffccba', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NAP_b42890807e8f81ae3cf09613fe6c1055', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SOY_f68885a587c25673ee1b486633dffa33', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NSP_458ec24f1e8b29bc3520960cf1de7c3f', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CMD_39c8c817f7a6d7a8311e9f7bec71b234', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NAP_8f692c3957138a59c281c3351ae4fb01', 'Hub 1', 'Hub 1', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_5ef60553cee8e0f06b983622ba849205', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_4659b9b6a1c9788da8d8d90329219978', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_ad1fdcb34d8f0854052eec20934b3d47', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_a4957a2156589d0d5c29735063e9a5ad', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_be6db2be947ac836df08e7d23a1c24f2', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CMD_3de4742868d508b34342dc97a1a45166', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_0d7606d19d9a535c23626f127bd21b2a', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'FCY_b5c78d595a3c432d0cad5f7d3cfe73a9', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SDL_8fe738d7e575d902a389f4c9319448c3', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LUA_7223402f4ad4861b22a08d9e0256d461', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'CMD_a8c5fc98cf45d8522532af2e02dc262f', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NKF_320cf74f2af034a4107b62f81467d0b8', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_bb8f5b3903853634ad7ebc79afa1785b', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SOY_308b5e6a36d5dbba972fa56f441250da', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'ILQ_91f416ce30961f796fdd97aa0c1db348', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LMR_be389a9abf76fa0b4a39ef8a1d9fc305', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_719aa100ca32e0bd7e9cb4294f45e2e2', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LMR_0c9f34bb33fa5a5082ca091a9b33c17d', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'AVH_62a142f1022faed3679a368209a64696', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SRS_c0455547763484ea0e0a5842c33a90e2', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LMR_ad721a0553e1afa5bb03ff45c2a9bf3b', 'Hub 3', 'Hub 3', 'W1', DATE '2026-11-20'),
        ('SURAT', 'ILQ_1084ee8e70adb6d8162ca45b330239f9', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_3a1e2891ac9053109f66fdceeae9d415', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_0543b6209879f9d35d2ebea8dfd122f4', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SRB_ba13ea49e78ea89f09116611a960efff', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'NKF_2f0affefd8c133f4f85d5e29cf00485d', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('NAVSARI', 'SRB_9450332f64ea5a8dde4d78220f15c5be', 'Hub 3', 'Hub 3', 'W1', DATE '2026-11-20'),
        ('SURAT', 'LSH_780af2dcbcadd337c05f007691abe2a5', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SDL_d7deca0ab5d807852b08364d9bf76f46', 'Hub 1', 'Hub 1', 'W1', DATE '2026-11-20'),
        ('SURAT', 'MOJ_8ab423c06fe967a5eecc1742681fe971', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'EPS_8e08c9d543e74ba8303e3be6c76b3531', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20'),
        ('SURAT', 'SOY_290ca0ccc4d6b630a79fb11d35f1b5ac', 'Hub 2', 'Hub 2', 'W1', DATE '2026-11-20')
        AS t(city, seller_id, old_ph, new_ph, wave, transition_date)
    )
),
ship AS (
    SELECT tm.city, tm.seller_id, tm.old_ph, tm.new_ph, tm.wave, tm.transition_date,
           ext.vendor_tracking_id,
           DATEDIFF(
               TO_DATE(CAST(ext.shipment_received_at_origin_date_key AS STRING), 'yyyyMMdd'),
               tm.transition_date
           ) AS rel_day,
           ext.fsd_first_dh_received_date_key AS dh_in,
           ext.fsd_first_ofd_date_key AS first_ofd,
           ext.shipped_lpd,
           ext.ext_breach_bucket,
           ext.rto_create_date_key,
           ext.ekl_shipment_type,
           ext.shipment_current_status,
           ext.mp_current_status
    FROM bigfoot_external_neo.scp_fsgde_ns__externalisation_l1_scala_fact ext
    INNER JOIN tm ON ext.seller_id = tm.seller_id
    WHERE ext.seller_type NOT IN ('Non-FA','FA','WSR','MYN','MYS','FKW','FKH','MYE',
                                  'MP_FBF_SELLER','MP_NON_FBF_SELLER','SF2','SF3','SF4')
      AND LOWER(ext.ekl_shipment_type) NOT IN ('rvp')
      AND ext.vendor_tracking_id NOT LIKE 'FMP%'
      AND ext.shipment_received_at_origin_date_key
          BETWEEN CAST(DATE_FORMAT(DATE_SUB(tm.transition_date, 30), 'yyyyMMdd') AS BIGINT)
              AND CAST(DATE_FORMAT(DATE_ADD(tm.transition_date, 30), 'yyyyMMdd') AS BIGINT)
),
ship_ids AS (
    SELECT DISTINCT vendor_tracking_id FROM ship
),
fa AS (
    SELECT t.vendor_tracking_id,
           MAX(CASE WHEN t.shipment_actioned_flag = 1 THEN 1 ELSE 0 END) AS fa_delivered
    FROM bigfoot_external_neo.scp_fsgde_ns__lastmile_tasklist_base_fact t
    INNER JOIN ship_ids s ON t.vendor_tracking_id = s.vendor_tracking_id
    WHERE LOWER(t.tasklist_type) = 'runsheet'
      AND LOWER(t.attempt_type) = 'customer'
      AND t.attempt_no = 1
      AND t.seller_type NOT IN ('Non-FA','FA','WSR','MYN','MYS','FKW','FKH','MYE',
                                'MP_FBF_SELLER','MP_NON_FBF_SELLER','SF2','SF3','SF4','SF6','SF7')
      AND LOWER(t.facility_type) NOT IN ('large')
    GROUP BY t.vendor_tracking_id
)
SELECT s.city, s.wave, s.transition_date,
       CASE WHEN s.rel_day < 0 THEN 'Pre' WHEN s.rel_day = 0 THEN 'Transition' ELSE 'Post' END AS period,
       s.rel_day,
       COUNT(DISTINCT s.vendor_tracking_id) AS phin,
       COUNT(DISTINCT CASE WHEN LOWER(s.ekl_shipment_type) = 'forward'
             AND LOWER(s.shipment_current_status) IN ('delivered','delivery_update')
             THEN s.vendor_tracking_id END) AS conv_num,
       COUNT(DISTINCT CASE WHEN s.dh_in IS NOT NULL THEN s.vendor_tracking_id END) AS dhin,
       COUNT(DISTINCT CASE WHEN s.dh_in = s.first_ofd THEN s.vendor_tracking_id END) AS d0_ofd,
       COUNT(DISTINCT CASE WHEN fa.vendor_tracking_id IS NOT NULL THEN s.vendor_tracking_id END) AS fac_deno,
       COUNT(DISTINCT CASE WHEN fa.fa_delivered = 1 THEN s.vendor_tracking_id END) AS fac_num,
       COUNT(DISTINCT CASE WHEN LOWER(s.ekl_shipment_type) IN ('approved_rto','unapproved_rto')
             AND LOWER(s.mp_current_status) NOT IN ('cancelled','pickup_reattempt')
             THEN s.vendor_tracking_id END) AS rto_den,
       COUNT(DISTINCT CASE WHEN LOWER(s.ekl_shipment_type) IN ('approved_rto','unapproved_rto')
             AND LOWER(s.mp_current_status) NOT IN ('cancelled','pickup_reattempt')
             AND s.first_ofd IS NULL THEN s.vendor_tracking_id END) AS zrto_num,
       COUNT(DISTINCT CASE WHEN s.shipped_lpd IS NOT NULL THEN s.vendor_tracking_id END) AS breach_den,
       COUNT(DISTINCT CASE WHEN s.shipped_lpd IS NOT NULL
             AND s.ext_breach_bucket NOT IN (
                 '01 Future LPD','02 Delivered by promise','03 Genuine OFD by promise','05 RTO by promise')
             THEN s.vendor_tracking_id END) AS breach_num,
       COUNT(DISTINCT CASE WHEN s.shipped_lpd IS NOT NULL
             AND s.ext_breach_bucket NOT IN (
                 '01 Future LPD','02 Delivered by promise','03 Genuine OFD by promise','05 RTO by promise')
             AND DATEDIFF(
                 COALESCE(
                     TO_DATE(CAST(s.first_ofd AS STRING), 'yyyyMMdd'),
                     TO_DATE(CAST(s.rto_create_date_key AS STRING), 'yyyyMMdd'),
                     CURRENT_DATE()
                 ),
                 s.shipped_lpd
             ) > 1
             THEN s.vendor_tracking_id END) AS breach_plus1_num
FROM ship s
LEFT JOIN fa ON fa.vendor_tracking_id = s.vendor_tracking_id
GROUP BY s.city, s.wave, s.transition_date,
         CASE WHEN s.rel_day < 0 THEN 'Pre' WHEN s.rel_day = 0 THEN 'Transition' ELSE 'Post' END,
         s.rel_day
ORDER BY s.city, period, s.rel_day
