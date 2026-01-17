from datetime import datetime
from typing import Dict, Any, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import CustomException
from app.services.cloudinary_service import CloudinaryService
from app.services.multi_image_service import multi_image_service


class GallosService:
    """Servicio para consultas y operaciones de gallos."""

    @staticmethod
    def _row_to_dict(gallo) -> Dict[str, Any]:
        return {
            "id": gallo.id,
            "user_id": gallo.user_id,
            "raza_id": gallo.raza_id,
            "nombre": gallo.nombre,
            "codigo_identificacion": gallo.codigo_identificacion,
            "fecha_nacimiento": gallo.fecha_nacimiento.isoformat() if gallo.fecha_nacimiento else None,
            "peso": str(gallo.peso) if gallo.peso else None,
            "altura": gallo.altura,
            "color": gallo.color,
            "estado": gallo.estado,
            "padre_id": gallo.padre_id,
            "madre_id": gallo.madre_id,
            "foto_principal_url": gallo.foto_principal_url,
            "url_foto_cloudinary": gallo.url_foto_cloudinary,
            "fotos_adicionales": gallo.fotos_adicionales,
            "procedencia": gallo.procedencia,
            "notas": gallo.notas,
            "color_placa": gallo.color_placa,
            "ubicacion_placa": gallo.ubicacion_placa,
            "color_patas": gallo.color_patas,
            "color_plumaje": gallo.color_plumaje,
            "criador": gallo.criador,
            "propietario_actual": gallo.propietario_actual,
            "observaciones": gallo.observaciones,
            "numero_registro": gallo.numero_registro,
            "tipo_registro": gallo.tipo_registro,
            "id_gallo_genealogico": gallo.id_gallo_genealogico,
            "created_at": gallo.created_at.isoformat() if gallo.created_at else None,
            "updated_at": gallo.updated_at.isoformat() if gallo.updated_at else None,
        }

    # ------------------------------------------------------------------
    # Lecturas
    # ------------------------------------------------------------------
    def get_principales(self, db: Session, user_id: int) -> Dict[str, Any]:
        query = text(
            """
            SELECT 
                o.id, o.user_id, o.raza_id, o.nombre, o.codigo_identificacion, 
                o.fecha_nacimiento, o.peso, o.altura, o.color, o.estado,
                o.padre_id, o.madre_id, o.foto_principal_url, o.fotos_adicionales,
                o.procedencia, o.notas, o.created_at, o.updated_at,
                o.id_gallo_genealogico, o.url_foto_cloudinary,
                o.color_placa, o.ubicacion_placa, o.color_patas, o.color_plumaje,
                o.criador, o.propietario_actual, o.observaciones,
                o.numero_registro, o.tipo_registro
            FROM gallos o 
            WHERE o.user_id = :user_id 
            AND (
                o.id IN (
                    SELECT DISTINCT g.id_gallo_genealogico 
                    FROM gallos g 
                    WHERE g.user_id = :user_id
                    AND g.id_gallo_genealogico IS NOT NULL
                )
            )
            ORDER BY o.created_at DESC
            """
        )
        result = db.execute(query, {"user_id": user_id})
        gallos_raw = result.fetchall()
        gallos_list = [self._row_to_dict(g) for g in gallos_raw]
        return {
            "success": True,
            "data": {
                "gallos": gallos_list,
                "total": len(gallos_list),
                "user_id": user_id,
                "tipo": "principales_distinct",
            },
            "message": f"Se encontraron {len(gallos_list)} gallos principales (cabezas de árbol)",
        }

    def get_all_by_user(self, db: Session, user_id: int) -> Dict[str, Any]:
        query = text(
            """
            SELECT 
                id, user_id, raza_id, nombre, codigo_identificacion, 
                fecha_nacimiento, peso, altura, color, estado,
                padre_id, madre_id, foto_principal_url, fotos_adicionales,
                procedencia, notas, created_at, updated_at,
                id_gallo_genealogico, url_foto_cloudinary,
                color_placa, ubicacion_placa, color_patas, color_plumaje,
                criador, propietario_actual, observaciones,
                numero_registro, tipo_registro
            FROM gallos 
            WHERE user_id = :user_id
            ORDER BY created_at DESC
            """
        )
        result = db.execute(query, {"user_id": user_id})
        gallos_raw = result.fetchall()
        gallos_list = [self._row_to_dict(g) for g in gallos_raw]
        return {
            "success": True,
            "data": {"gallos": gallos_list, "total": len(gallos_list)},
            "message": f"Se encontraron {len(gallos_list)} gallos",
        }

    # ------------------------------------------------------------------
    # CRUD básico
    # ------------------------------------------------------------------
    def create_gallo(self, db: Session, user_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        insert_gallo = text(
            """
            INSERT INTO gallos (
                user_id, nombre, codigo_identificacion, fecha_nacimiento,
                color_placa, ubicacion_placa, raza_id, peso, altura, color,
                estado, procedencia, notas, color_patas, color_plumaje,
                criador, propietario_actual, observaciones,
                tipo_registro, created_at, updated_at
            ) VALUES (
                :user_id, :nombre, :codigo, :fecha_nacimiento,
                :color_placa, :ubicacion_placa, :raza_id, :peso, :altura, :color,
                :estado, :procedencia, :notas, :color_patas, :color_plumaje,
                :criador, :propietario_actual, :observaciones,
                'principal', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            ) RETURNING id, created_at
            """
        )
        result_gallo = db.execute(insert_gallo, payload)
        row = result_gallo.fetchone()
        gallo_principal_id = row.id

        db.execute(
            text("UPDATE gallos SET id_gallo_genealogico = :id_genealogico WHERE id = :id"),
            {"id_genealogico": gallo_principal_id, "id": gallo_principal_id},
        )
        return {
            "id": gallo_principal_id,
            "id_gallo_genealogico": gallo_principal_id,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }

    def update_gallo(self, db: Session, gallo_id: int, user_id: int, payload: Dict[str, Any]) -> None:
        set_parts = []
        params = {"id": gallo_id, "user_id": user_id}
        for key, value in payload.items():
            set_parts.append(f"{key} = :{key}")
            params[key] = value
        set_parts.append("updated_at = CURRENT_TIMESTAMP")
        set_clause = ", ".join(set_parts)
        query = text(f"UPDATE gallos SET {set_clause} WHERE id = :id AND user_id = :user_id")
        db.execute(query, params)

    def delete_gallo_with_relations(self, db: Session, gallo_id: int, user_id: int) -> Dict[str, Any]:
        gallo = db.execute(
            text("SELECT * FROM gallos WHERE id = :id AND user_id = :user_id"),
            {"id": gallo_id, "user_id": user_id},
        ).fetchone()
        if not gallo:
            raise CustomException(status_code=404, message="Gallo no encontrado")

        # Eliminar fotos en Cloudinary (best effort)
        if gallo.codigo_identificacion:
            try:
                CloudinaryService.batch_delete_gallo_photos(
                    gallo_codigo=gallo.codigo_identificacion,
                    user_id=user_id,
                )
            except Exception:
                pass

        peleas_deleted = db.execute(text("DELETE FROM peleas WHERE gallo_id = :gallo_id"), {"gallo_id": gallo_id})
        topes_deleted = db.execute(text("DELETE FROM topes WHERE gallo_id = :gallo_id"), {"gallo_id": gallo_id})
        vacunas_deleted = db.execute(text("DELETE FROM vacunas WHERE gallo_id = :gallo_id"), {"gallo_id": gallo_id})

        familia_eliminada = 0
        if gallo.id_gallo_genealogico:
            if gallo.id == gallo.id_gallo_genealogico:
                familia_result = db.execute(
                    text(
                        """
                        DELETE FROM gallos 
                        WHERE id_gallo_genealogico = :genealogy_id 
                        AND user_id = :user_id
                        AND id != :gallo_id
                        """
                    ),
                    {"genealogy_id": gallo.id_gallo_genealogico, "user_id": user_id, "gallo_id": gallo_id},
                )
                familia_eliminada = familia_result.rowcount
            else:
                db.execute(
                    text("UPDATE gallos SET padre_id = NULL WHERE padre_id = :gallo_id AND user_id = :user_id"),
                    {"gallo_id": gallo_id, "user_id": user_id},
                )
                db.execute(
                    text("UPDATE gallos SET madre_id = NULL WHERE madre_id = :gallo_id AND user_id = :user_id"),
                    {"gallo_id": gallo_id, "user_id": user_id},
                )

        gallo_deleted = db.execute(
            text("DELETE FROM gallos WHERE id = :gallo_id AND user_id = :user_id"),
            {"gallo_id": gallo_id, "user_id": user_id},
        )
        if gallo_deleted.rowcount == 0:
            raise CustomException(status_code=404, message="No se pudo eliminar el gallo")

        db.commit()
        return {
            "gallo_eliminado": {
                "id": gallo_id,
                "nombre": gallo.nombre,
                "codigo": gallo.codigo_identificacion,
            },
            "recursos_eliminados": {
                "peleas": peleas_deleted.rowcount,
                "topes": topes_deleted.rowcount,
                "vacunas": vacunas_deleted.rowcount,
                "familia_genealogica": familia_eliminada,
            },
            "fotos_cloudinary": "eliminadas" if gallo.codigo_identificacion else "no_aplicable",
        }

    # ------------------------------------------------------------------
    # Fotos múltiples
    # ------------------------------------------------------------------
    async def actualizar_fotos_multiples(
        self,
        db: Session,
        user_id: int,
        gallo_id: int,
        fotos: Dict[str, Any],
        actualizar_principal: bool = False,
    ) -> Dict[str, Any]:
        gallo_result = db.execute(
            text(
                """
                SELECT id, nombre, codigo_identificacion, fotos_adicionales, foto_principal_url, url_foto_cloudinary
                FROM gallos
                WHERE id = :gallo_id AND user_id = :user_id
                """
            ),
            {"gallo_id": gallo_id, "user_id": user_id},
        ).first()

        if not gallo_result:
            raise CustomException(status_code=404, message=f"Gallo con ID {gallo_id} no encontrado o no tienes permisos")

        foto_actual = gallo_result.foto_principal_url or ""
        es_cloudinary = "cloudinary" in foto_actual.lower()

        foto_principal_subida = None
        fotos_adicionales_json = []
        fotos_subidas = 0

        async def _upload(file_obj, file_name):
            return await multi_image_service.upload_single_image(
                file=file_obj,
                folder=f"gallos/user_{user_id}/gallo_{gallo_id}",
                file_name=file_name,
                optimize=True,
            )

        # Principal (foto_1)
        foto_1 = fotos.get("foto_1")
        if foto_1 and getattr(foto_1, "filename", None):
            upload_result = await _upload(foto_1, f"gallo_{gallo_result.codigo_identificacion}_principal_{foto_1.filename}")
            if upload_result:
                foto_principal_subida = upload_result
                fotos_subidas += 1

        # Adicionales
        for idx, key in enumerate(["foto_2", "foto_3", "foto_4"], start=2):
            foto_file = fotos.get(key)
            if foto_file and getattr(foto_file, "filename", None):
                upload_result = await _upload(
                    foto_file,
                    f"gallo_{gallo_result.codigo_identificacion}_foto_{idx}_{foto_file.filename}",
                )
                if upload_result:
                    fotos_subidas += 1
                    fotos_adicionales_json.append(
                        {
                            "url": upload_result["url"],
                            "url_optimized": upload_result["url"],
                            "orden": idx,
                            "es_principal": False,
                            "descripcion": f"Foto {idx}",
                            "file_id": upload_result.get("file_id"),
                            "uploaded_at": datetime.now().isoformat(),
                            "file_size": upload_result.get("size"),
                            "filename_original": foto_file.filename,
                        }
                    )

        if fotos_subidas == 0:
            raise CustomException(status_code=400, message="No se pudo subir ninguna foto. Verifica los archivos.")

        debe_actualizar_principal = (not gallo_result.foto_principal_url) or es_cloudinary or actualizar_principal
        foto_principal_url = gallo_result.foto_principal_url
        cloudinary_url = gallo_result.url_foto_cloudinary or foto_principal_url

        if debe_actualizar_principal and foto_principal_subida:
            foto_principal_url = foto_principal_subida["url"]
            cloudinary_url = foto_principal_subida["url"]
            db.execute(
                text(
                    """
                    UPDATE gallos
                    SET foto_principal_url = :foto_url, url_foto_cloudinary = :foto_url
                    WHERE id = :id
                    """
                ),
                {"foto_url": foto_principal_url, "id": gallo_id},
            )

        # Armar JSON final de fotos adicionales
        fotos_json = []
        if foto_principal_url:
            fotos_json.append(
                {
                    "url": foto_principal_url,
                    "url_optimized": cloudinary_url,
                    "orden": 1,
                    "es_principal": True,
                    "descripcion": "Foto Principal",
                    "uploaded_at": datetime.now().isoformat(),
                    "source": "api_update",
                }
            )
        fotos_json.extend(fotos_adicionales_json)

        db.execute(
            text("UPDATE gallos SET fotos_adicionales = :fotos_json WHERE id = :id"),
            {"fotos_json": json.dumps(fotos_json), "id": gallo_id},
        )
        db.commit()

        return {
            "gallo_id": gallo_id,
            "foto_principal_url": foto_principal_url,
            "fotos_subidas": fotos_subidas,
            "total_fotos_guardadas": len(fotos_json),
            "fotos": fotos_json,
        }


gallos_service = GallosService()
