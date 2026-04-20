-- ============================================================
-- Script DDL - Sistema de Conciliación SAP vs Máximo
-- Motor: MySQL 5.7+ / MariaDB (XAMPP)
-- Charset: utf8mb4 | Collation: utf8mb4_general_ci
-- ============================================================
-- Ejecutar con: mysql -u root -p < schema.sql
-- O pegarlo directamente en phpMyAdmin / MySQL Workbench
-- ============================================================


-- Crear la base de datos (si no existe)
CREATE DATABASE IF NOT EXISTS conciliacion_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_general_ci;

USE conciliacion_db;


-- ── Tabla: cargas ────────────────────────────────────────────────────────────
-- Cabecera de cada proceso de importación y conciliación.
-- Agrupa registros SAP, Máximo e inconsistencias por ejecución.
CREATE TABLE IF NOT EXISTS cargas (
    id                      INT UNSIGNED        NOT NULL AUTO_INCREMENT,
    nombre_archivo_sap      VARCHAR(255)        NOT NULL COMMENT 'Nombre del archivo Excel de SAP',
    nombre_archivo_maximo   VARCHAR(255)        NOT NULL COMMENT 'Nombre del archivo Excel de Máximo',
    fecha_carga             DATETIME            NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado                  ENUM(
                                'PENDIENTE',
                                'CARGADO',
                                'COMPLETADO',
                                'ERROR'
                            )                   NOT NULL DEFAULT 'PENDIENTE',
    total_registros_sap     INT UNSIGNED,
    total_registros_maximo  INT UNSIGNED,
    total_inconsistencias   INT UNSIGNED,
    PRIMARY KEY (id),
    INDEX idx_cargas_fecha (fecha_carga DESC),
    INDEX idx_cargas_estado (estado)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_general_ci
  COMMENT='Registro de cada proceso de conciliación ejecutado';


-- ── Tabla: registros_sap ─────────────────────────────────────────────────────
-- Datos importados desde el archivo Excel de SAP.
CREATE TABLE IF NOT EXISTS registros_sap (
    id              INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    carga_id        INT UNSIGNED    NOT NULL COMMENT 'FK a cargas',
    ot              VARCHAR(100)    NOT NULL COMMENT 'Orden de Trabajo',
    orden           VARCHAR(100)    NOT NULL COMMENT 'Número de Orden',
    valor_cotizado  DECIMAL(18,4)   NOT NULL COMMENT 'Valor cotizado en SAP',
    creado_en       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT fk_rsap_carga
        FOREIGN KEY (carga_id) REFERENCES cargas(id)
        ON DELETE CASCADE
        ON UPDATE RESTRICT,
    INDEX idx_rsap_carga  (carga_id),
    INDEX idx_rsap_ot     (ot),
    INDEX idx_rsap_orden  (orden),
    INDEX idx_rsap_ot_ord (ot, orden)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_general_ci
  COMMENT='Registros importados desde Excel SAP';


-- ── Tabla: registros_maximo ──────────────────────────────────────────────────
-- Datos importados desde el archivo Excel de Máximo.
CREATE TABLE IF NOT EXISTS registros_maximo (
    id              INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    carga_id        INT UNSIGNED    NOT NULL COMMENT 'FK a cargas',
    ot              VARCHAR(100)    NOT NULL COMMENT 'Orden de Trabajo',
    orden           VARCHAR(100)    NOT NULL COMMENT 'Número de Orden',
    valor_cotizado  DECIMAL(18,4)   NOT NULL COMMENT 'Valor cotizado en Máximo',
    creado_en       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT fk_rmax_carga
        FOREIGN KEY (carga_id) REFERENCES cargas(id)
        ON DELETE CASCADE
        ON UPDATE RESTRICT,
    INDEX idx_rmax_carga  (carga_id),
    INDEX idx_rmax_ot     (ot),
    INDEX idx_rmax_orden  (orden),
    INDEX idx_rmax_ot_ord (ot, orden)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_general_ci
  COMMENT='Registros importados desde Excel Máximo';


-- ── Tabla: inconsistencias ───────────────────────────────────────────────────
-- Resultado de la conciliación: una fila por discrepancia detectada.
CREATE TABLE IF NOT EXISTS inconsistencias (
    id                  INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    carga_id            INT UNSIGNED    NOT NULL COMMENT 'FK a cargas',
    ot                  VARCHAR(100)    NOT NULL COMMENT 'OT afectada',
    orden               VARCHAR(100)             COMMENT 'Orden afectada (NULL si la inconsistencia es a nivel OT)',
    tipo_inconsistencia ENUM(
                            'OT_FALTANTE_EN_MAXIMO',
                            'OT_FALTANTE_EN_SAP',
                            'ORDEN_FALTANTE_EN_MAXIMO',
                            'ORDEN_FALTANTE_EN_SAP',
                            'VALOR_DIFERENTE'
                        )               NOT NULL,
    valor_sap           DECIMAL(18,4)            COMMENT 'Valor en SAP (solo para VALOR_DIFERENTE)',
    valor_maximo        DECIMAL(18,4)            COMMENT 'Valor en Máximo (solo para VALOR_DIFERENTE)',
    diferencia          DECIMAL(18,4)            COMMENT 'ABS(valor_sap - valor_maximo)',
    descripcion         TEXT                     COMMENT 'Descripción legible de la inconsistencia',
    detectada_en        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT fk_inc_carga
        FOREIGN KEY (carga_id) REFERENCES cargas(id)
        ON DELETE CASCADE
        ON UPDATE RESTRICT,
    INDEX idx_inc_carga (carga_id),
    INDEX idx_inc_tipo  (tipo_inconsistencia),
    INDEX idx_inc_ot    (ot)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_general_ci
  COMMENT='Inconsistencias detectadas por la conciliación';


-- ── Vista: resumen_por_carga ─────────────────────────────────────────────────
-- Resumen estadístico por proceso de conciliación.
CREATE OR REPLACE VIEW resumen_por_carga AS
SELECT
    c.id                                                            AS carga_id,
    c.nombre_archivo_sap,
    c.nombre_archivo_maximo,
    c.fecha_carga,
    c.estado,
    c.total_registros_sap,
    c.total_registros_maximo,
    COUNT(i.id)                                                     AS total_inconsistencias,
    SUM(i.tipo_inconsistencia = 'OT_FALTANTE_EN_MAXIMO')           AS ot_faltante_maximo,
    SUM(i.tipo_inconsistencia = 'OT_FALTANTE_EN_SAP')              AS ot_faltante_sap,
    SUM(i.tipo_inconsistencia = 'ORDEN_FALTANTE_EN_MAXIMO')        AS orden_faltante_maximo,
    SUM(i.tipo_inconsistencia = 'ORDEN_FALTANTE_EN_SAP')           AS orden_faltante_sap,
    SUM(i.tipo_inconsistencia = 'VALOR_DIFERENTE')                 AS valores_diferentes
FROM cargas c
LEFT JOIN inconsistencias i ON i.carga_id = c.id
GROUP BY
    c.id,
    c.nombre_archivo_sap,
    c.nombre_archivo_maximo,
    c.fecha_carga,
    c.estado,
    c.total_registros_sap,
    c.total_registros_maximo;
