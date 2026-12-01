SELECT
    pickup_city,
    ph_name,
    seller_id,
    created_date,
    COUNT(DISTINCT vendor_tracking_id) AS shipment_count,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 0 THEN vendor_tracking_id END) AS d0_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 1 THEN vendor_tracking_id END) AS d1_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 2 THEN vendor_tracking_id END) AS d2_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 3 THEN vendor_tracking_id END) AS d3_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days > 3 THEN vendor_tracking_id END) AS gt_d3_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days IS NULL THEN vendor_tracking_id END) AS not_picked_up,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 0 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d0_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 1 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d1_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 2 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d2_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 3 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d3_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days > 3 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS gt_d3_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days IS NULL THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS not_picked_up_percent
FROM (
    SELECT
        ext.seller_id,
        ext.vendor_tracking_id,
        TO_DATE(FROM_UNIXTIME(UNIX_TIMESTAMP(CAST(ext.shipment_created_at_date_key AS STRING), 'yyyyMMdd'))) AS created_date,
        COALESCE(ph_first.name, ph_mp.name, ph_prof.name, ph_src.name, ph_origin.name) AS ph_name,
        CASE
            WHEN p1.city IN ('GURGAON', 'PATAUDI', 'GHAZIABAD', 'NOIDA', 'GAUTAM BUDDHA NAGAR')
              OR UPPER(p1.city_combined) = 'NCR'
              OR UPPER(p1.city) IN ('DELHI', 'NEW DELHI') THEN 'Delhi'
            WHEN UPPER(p1.city_combined) = 'MUMBAI' OR UPPER(p1.city) = 'MUMBAI' THEN 'Mumbai'
            WHEN UPPER(p1.city_combined) = 'KOLKATA' OR UPPER(p1.city) = 'KOLKATA' THEN 'Kolkata'
            WHEN UPPER(p1.city_combined) = 'AHMEDABAD' OR UPPER(p1.city) = 'AHMEDABAD' THEN 'Ahmedabad'
            WHEN UPPER(p1.city_combined) = 'SURAT' OR UPPER(p1.city) = 'SURAT' THEN 'Surat'
            WHEN UPPER(p1.city_combined) IN ('BANGALORE', 'BENGALURU', 'BLR')
              OR UPPER(p1.city) IN ('BANGALORE', 'BENGALURU') THEN 'BLR'
        END AS pickup_city,
        CASE
            WHEN ext.shipment_received_at_origin_date_key IS NULL THEN NULL
            ELSE DATEDIFF(
                TO_DATE(FROM_UNIXTIME(UNIX_TIMESTAMP(CAST(ext.shipment_received_at_origin_date_key AS STRING), 'yyyyMMdd'))),
                TO_DATE(FROM_UNIXTIME(UNIX_TIMESTAMP(CAST(ext.shipment_created_at_date_key AS STRING), 'yyyyMMdd')))
            )
        END AS pickup_lag_days
    FROM bigfoot_external_neo.scp_fsgde_ns__externalisation_l1_scala_fact ext
    INNER JOIN (
        SELECT logistics_geo_hive_dim_key, pincode, city,
            CASE WHEN city IN ('GURGAON', 'PATAUDI', 'GHAZIABAD', 'NOIDA', 'GAUTAM BUDDHA NAGAR')
                THEN 'NCR' ELSE city_combined END AS city_combined
        FROM bigfoot_external_neo.scp_ekl__logistics_geo_hive_dim
    ) p1 ON ext.source_pincode_key = p1.logistics_geo_hive_dim_key
    LEFT JOIN bigfoot_external_neo.scp_ekl__ekart_mdm_facility_mapper_dim ph_first
        ON ext.shipment_first_received_hub_id_key = ph_first.ekart_mdm_facility_mapper_dim_key
    LEFT JOIN bigfoot_external_neo.scp_ekl__ekart_mdm_facility_mapper_dim ph_mp
        ON ext.mp_pickup_hub_key = ph_mp.ekart_mdm_facility_mapper_dim_key
    LEFT JOIN bigfoot_external_neo.scp_ekl__ekart_mdm_facility_mapper_dim ph_prof
        ON ext.profiled_hub_id_key = ph_prof.ekart_mdm_facility_mapper_dim_key
    LEFT JOIN bigfoot_external_neo.scp_ekl__ekart_mdm_facility_mapper_dim ph_src
        ON ext.source_hub_key = ph_src.ekart_mdm_facility_mapper_dim_key
    LEFT JOIN bigfoot_external_neo.scp_ekl__ekart_mdm_facility_mapper_dim ph_origin
        ON ext.shipment_origin_facility_id_key = ph_origin.ekart_mdm_facility_mapper_dim_key
    WHERE ext.seller_type NOT IN (
            'Non-FA','FA','WSR','MYN','MYS','FKW','FKH','MYE',
            'MP_FBF_SELLER','MP_NON_FBF_SELLER','SF2','SF3','SF4'
        )
      AND LOWER(ext.ekl_shipment_type) NOT IN ('rvp')
      AND ext.vendor_tracking_id NOT LIKE 'FMP%'
      AND ext.shipment_created_at_date_key BETWEEN 20260901 AND 20261201
      AND ext.seller_id IN (
        'EPS_878d69290fbbcd608c0b8e06719e3e65',
        'SDL_e324fbd611cd3168969db9a2988d6dd5',
        'NAP_3e66430fa21f7cf0305d3c71128386d1',
        'EPS_9eeb833a22152ade27013d3a3fb6e3b1',
        'EPS_b54b878423e2d3283621ee86ecec61f2',
        'EPS_ff06c69c1b5ba1fe08ce90bbc175c46f',
        'ILQ_f93e53846fe6ea478ed42dec815489b0',
        'SOY_2c917bab050a2eea125ffc03f0c45733',
        'SOY_851ded1c826f7cfee886680e6760ea29',
        'LSH_146d613c32a0474fb628c24c188a7b07',
        'LSH_ababada1ccad05d74502980be8200f7c',
        'LSH_d4770e9a06a4d29a3aa7eddcc0076859',
        'LSH_d5d07f90c7943c4b2da112668d4c3959',
        'LSH_e80629d77f5652f271c42d0f58e3fd8b',
        'LSH_fdcfa630eaf454fd3a42c110b69f471a',
        'SDL_0622c70f300da2e6c32454c6f7ef0741',
        'SDL_1e45738bf1286b60b23be95003de9c0c',
        'SDL_2751ec94f60271cd38e3855b25b340a2',
        'SDL_36bc8952cf07757876d3dfa1b97a4832',
        'SDL_75a36af526a54b30200ffb08c5f28211',
        'SDL_77b387a33e46490957037fb130e4da3f',
        'SDL_8078b25dae5f7b1ac905089791e96251',
        'SDL_8881b5e7324a6b9a59a3f7218ee35b6d',
        'SDL_8fa5edbbd9e7732c76b785f75cda3079',
        'SDL_b62481dd4edc7115019e14dc194daa91',
        'SDL_bcfa082b41606a7b9a986e093171208c',
        'SDL_cf53210993bc735dbbeb1e0c13574630',
        'SDL_d78bbacf3daeadd87ddd2201d6b4dbc2',
        'SDL_f2159fd2d6cbbf48eb91c16e0140769f',
        'DSA_c6220a5a5bff2fff5d93d03c4a010fba',
        'LMR_16ed4c8b931cb8f4cef25fec944bbc89',
        'LMR_276c8a2707689a100849f71fc07e376d',
        'LMR_68774f2ca739cb2f1bd85214dde25d11',
        'LMR_7ac0c220ba5c7a9d039ffbaea2a9bb7b',
        'LMR_ad5be264132a83532add61b43fff6df3',
        'CMD_c29592bf1ded3939925231a1436f48eb',
        'NAP_9efff71da308fd0cad284b5f6853f8b2',
        'SMV_19a94c5a93b7578d283283dbacfe8d9',
        'SMV_d3ce1f4afbf8ba879c1804cae0311c14',
        'NAP_f0ba7a059cc6a666ac33f00f8bd19635',
        'NAP_79f30356636526006292a007bb1ab740',
        'NAP_3a1e98b53c7fa261e3285edd69c2c3c7',
        'NAP_8c02c7fc171718d409bd98853ec804e9',
        'NAP_f5b57e075943db45830e6a3bfc8b657e',
        'NAP_04eefb6acd108e9f3e5a3ce6771e6a33',
        'NAP_4726d6e5581f5b28c3804049ab7649af',
        'NAP_c58bc713b3eddaea1f5bb88d62a6556e',
        'NME_ab19e211cff5af968612a647302e181c',
        'DSA_ff668f77a3ea55bb76ea7c46499b2b3b',
        'RDD_8973e465bca9fb1aaeaa9b39eb227d23',
        'NBC_a773767166ef1c790d48562fc9b6ddfb',
        'NBC_f98b3aae81f821cbf6e633535d5e197c',
        'NBC_d4f883d04da3e2c083697d0b0ad34400',
        'NBC_69c72d2cc74cb7ec0f1b2588f3ed4fec',
        'NBC_395aa68b38259bc4eb769dfba85f5201',
        'FCY_9f98b516c4d549665d4661a40713a338',
        'FCY_d69b2547dd1119f4a7c264ffc410f9a1',
        'SSR_187f5ececc9aa4c294f3410d8af9cc1e'
      )
) ship
WHERE pickup_city IS NOT NULL
GROUP BY pickup_city, ph_name, seller_id, created_date
ORDER BY pickup_city, ph_name, seller_id, created_date