from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List, Optional
import pandas as pd
import io
import os
import csv as csv_module
from uuid import UUID
from datetime import date, datetime
from pathlib import Path

from ..database import get_database_session
from ..models import ShuttleRegistration, ShuttleSchedule, Shuttle, Company
from ..schemas import MessageResponse
from ..auth import get_current_active_user, AdminUser
from ..logging_manager import logger_manager

router = APIRouter()

# Configure CSV upload directory
UPLOAD_DIR = Path("uploads/csv")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/upload-and-process")
async def upload_and_process_csv(
    csvFile: UploadFile = File(...),
    shuttle_id: str = Form(...),
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    if not csvFile.filename or not csvFile.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV"
        )

    try:
        # Verify shuttle exists
        result = await db.execute(
            select(Shuttle).where(Shuttle.id == UUID(shuttle_id))
        )
        shuttle = result.scalar_one_or_none()

        if not shuttle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shuttle not found"
            )

        # Read CSV file
        content = await csvFile.read()
        csv_text = content.decode('utf-8')
        csv_reader = csv_module.DictReader(io.StringIO(csv_text))

        # Delete existing schedules for this shuttle
        await db.execute(
            delete(ShuttleSchedule).where(ShuttleSchedule.shuttle_id == UUID(shuttle_id))
        )

        processed_count = 0
        errors = []

        for row_num, row in enumerate(csv_reader, start=1):
            try:
                # Extract data from CSV row
                time_slot = row.get('time_slot', '').strip()
                route_description = row.get('route_description', '').strip()
                sort_order = row.get('sort_order', str(row_num)).strip()
                is_break = row.get('is_break', 'false').strip().lower() in ['true', '1', 'yes']

                if not time_slot:
                    errors.append(f"Row {row_num}: Missing time_slot")
                    continue

                # Create schedule entry
                schedule = ShuttleSchedule(
                    shuttle_id=UUID(shuttle_id),
                    time_slot=time_slot,
                    route_description=route_description or '',
                    is_break=is_break,
                    sort_order=int(sort_order) if sort_order.isdigit() else row_num,
                    is_active=True
                )

                db.add(schedule)
                processed_count += 1

            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")
                logger_manager.error(f"Error processing CSV row {row_num}", {
                    "error": str(e),
                    "shuttle_id": shuttle_id
                })

        # Update shuttle CSV status
        shuttle.csv_status = 'success' if processed_count > 0 else 'error'
        shuttle.csv_uploaded_at = datetime.utcnow()

        # Save file path
        filename = f"{shuttle_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = UPLOAD_DIR / filename
        file_path.write_text(csv_text)
        shuttle.csv_file_path = str(file_path)

        await db.commit()

        logger_manager.info(f"CSV processed for shuttle {shuttle_id}", {
            "processed_records": processed_count,
            "errors_count": len(errors),
            "shuttle_id": shuttle_id
        })

        response_message = f"Successfully processed {processed_count} records"
        if errors:
            response_message += f". Errors: {len(errors)} rows failed"

        return {
            "success": True,
            "processed_records": processed_count,
            "filename": filename,
            "message": response_message,
            "errors": errors[:10] if errors else []
        }

    except Exception as e:
        logger_manager.error(f"Error processing CSV upload", {
            "error": str(e),
            "shuttle_id": shuttle_id
        })
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing CSV: {str(e)}"
        )

@router.post("/upload")
async def upload_csv_file(
    csvFile: UploadFile = File(...),
    shuttle_id: str = Form(...),
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    if not csvFile.filename or not csvFile.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV"
        )

    try:
        # Verify shuttle exists
        result = await db.execute(
            select(Shuttle).where(Shuttle.id == UUID(shuttle_id))
        )
        shuttle = result.scalar_one_or_none()

        if not shuttle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shuttle not found"
            )

        # Save file
        content = await csvFile.read()
        filename = f"{shuttle_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = UPLOAD_DIR / filename
        file_path.write_bytes(content)

        # Update shuttle
        shuttle.csv_file_path = str(file_path)
        shuttle.csv_uploaded_at = datetime.utcnow()
        shuttle.csv_status = 'uploaded'
        await db.commit()

        logger_manager.info(f"CSV uploaded for shuttle {shuttle_id}", {
            "filename": filename,
            "shuttle_id": shuttle_id
        })

        return {
            "filename": filename,
            "originalName": csvFile.filename
        }

    except Exception as e:
        logger_manager.error(f"Error uploading CSV", {
            "error": str(e),
            "shuttle_id": shuttle_id
        })
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading CSV: {str(e)}"
        )

@router.post("/process")
async def process_csv_file(
    shuttle_id: str = Form(...),
    file_path: str = Form(...),
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    try:
        # Verify shuttle exists
        result = await db.execute(
            select(Shuttle).where(Shuttle.id == UUID(shuttle_id))
        )
        shuttle = result.scalar_one_or_none()

        if not shuttle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shuttle not found"
            )

        # Verify file exists
        csv_file = Path(file_path)
        if not csv_file.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="CSV file not found"
            )

        # Read and process CSV
        csv_text = csv_file.read_text()
        csv_reader = csv_module.DictReader(io.StringIO(csv_text))

        # Delete existing schedules for this shuttle
        await db.execute(
            delete(ShuttleSchedule).where(ShuttleSchedule.shuttle_id == UUID(shuttle_id))
        )

        processed_count = 0
        errors = []

        for row_num, row in enumerate(csv_reader, start=1):
            try:
                time_slot = row.get('time_slot', '').strip()
                route_description = row.get('route_description', '').strip()
                sort_order = row.get('sort_order', str(row_num)).strip()
                is_break = row.get('is_break', 'false').strip().lower() in ['true', '1', 'yes']

                if not time_slot:
                    errors.append(f"Row {row_num}: Missing time_slot")
                    continue

                schedule = ShuttleSchedule(
                    shuttle_id=UUID(shuttle_id),
                    time_slot=time_slot,
                    route_description=route_description or '',
                    is_break=is_break,
                    sort_order=int(sort_order) if sort_order.isdigit() else row_num,
                    is_active=True
                )

                db.add(schedule)
                processed_count += 1

            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")

        # Update shuttle status
        shuttle.csv_status = 'success' if processed_count > 0 else 'error'
        await db.commit()

        return {
            "success": True,
            "processed_records": processed_count,
            "errors": errors[:10] if errors else []
        }

    except Exception as e:
        logger_manager.error(f"Error processing CSV file", {
            "error": str(e),
            "shuttle_id": shuttle_id
        })
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing CSV: {str(e)}"
        )

@router.delete("/file/{filename}")
async def delete_csv_file(
    filename: str,
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    try:
        file_path = UPLOAD_DIR / filename
        if file_path.exists():
            file_path.unlink()
            logger_manager.info(f"CSV file deleted: {filename}")
            return {"message": "File deleted successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
    except Exception as e:
        logger_manager.error(f"Error deleting CSV file", {
            "error": str(e),
            "filename": filename
        })
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting file: {str(e)}"
        )

@router.get("/logs/{shuttle_id}")
async def get_csv_processing_logs(
    shuttle_id: str,
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    try:
        result = await db.execute(
            select(Shuttle).where(Shuttle.id == UUID(shuttle_id))
        )
        shuttle = result.scalar_one_or_none()

        if not shuttle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shuttle not found"
            )

        return {
            "shuttle_id": shuttle_id,
            "csv_file_path": shuttle.csv_file_path,
            "csv_uploaded_at": shuttle.csv_uploaded_at,
            "csv_status": shuttle.csv_status
        }

    except Exception as e:
        logger_manager.error(f"Error getting CSV logs", {
            "error": str(e),
            "shuttle_id": shuttle_id
        })
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting logs: {str(e)}"
        )

@router.post("/import-registrations", response_model=MessageResponse)
async def import_registrations_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV"
        )
    
    try:
        # Read CSV file
        content = await file.read()
        csv_data = pd.read_csv(io.StringIO(content.decode('utf-8')))
        
        # Validate required columns
        required_columns = ['schedule_id', 'passenger_name', 'passenger_phone', 'registration_date']
        missing_columns = [col for col in required_columns if col not in csv_data.columns]
        
        if missing_columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required columns: {missing_columns}"
            )
        
        imported_count = 0
        errors = []
        
        for index, row in csv_data.iterrows():
            try:
                # Verify schedule exists
                schedule_result = await db.execute(
                    select(ShuttleSchedule).where(ShuttleSchedule.id == row['schedule_id'])
                )
                if not schedule_result.scalar_one_or_none():
                    errors.append(f"Row {index + 1}: Schedule {row['schedule_id']} not found")
                    continue
                
                # Create registration
                registration = ShuttleRegistration(
                    schedule_id=row['schedule_id'],
                    passenger_name=row['passenger_name'],
                    passenger_phone=row['passenger_phone'],
                    passenger_email=row.get('passenger_email'),
                    registration_date=pd.to_datetime(row['registration_date']).date(),
                    status=row.get('status', 'confirmed')
                )
                
                db.add(registration)
                imported_count += 1
                
            except Exception as e:
                errors.append(f"Row {index + 1}: {str(e)}")
        
        if imported_count > 0:
            await db.commit()
        
        message = f"Successfully imported {imported_count} registrations"
        if errors:
            message += f". Errors: {'; '.join(errors[:5])}"  # Show first 5 errors
        
        return MessageResponse(message=message)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing CSV: {str(e)}"
        )

@router.get("/export-registrations")
async def export_registrations_csv(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    # Build query with joins to get related data
    query = select(
        ShuttleRegistration.passenger_name,
        ShuttleRegistration.passenger_phone,
        ShuttleRegistration.passenger_email,
        ShuttleRegistration.registration_date,
        ShuttleRegistration.status,
        ShuttleSchedule.departure_time,
        ShuttleSchedule.route_type,
        ShuttleSchedule.direction,
        Shuttle.name.label('shuttle_name'),
        Company.name.label('company_name')
    ).select_from(
        ShuttleRegistration
        .join(ShuttleSchedule)
        .join(Shuttle)
        .join(Company)
    ).where(ShuttleRegistration.status == 'confirmed')
    
    # Add date filters if provided
    if start_date:
        query = query.where(ShuttleRegistration.registration_date >= start_date)
    if end_date:
        query = query.where(ShuttleRegistration.registration_date <= end_date)
    
    query = query.order_by(ShuttleRegistration.registration_date, ShuttleSchedule.departure_time)
    
    result = await db.execute(query)
    rows = result.all()
    
    # Convert to DataFrame
    data = []
    for row in rows:
        data.append({
            'Passenger Name': row.passenger_name,
            'Phone': row.passenger_phone,
            'Email': row.passenger_email or '',
            'Date': row.registration_date.isoformat(),
            'Time': str(row.departure_time),
            'Route': row.route_type,
            'Direction': row.direction,
            'Shuttle': row.shuttle_name,
            'Company': row.company_name,
            'Status': row.status
        })
    
    df = pd.DataFrame(data)
    
    # Create CSV string
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_content = csv_buffer.getvalue()
    
    # Return as streaming response
    return StreamingResponse(
        io.BytesIO(csv_content.encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=registrations_export.csv"}
    )

@router.post("/import-schedules", response_model=MessageResponse)
async def import_schedules_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV"
        )
    
    try:
        # Read CSV file
        content = await file.read()
        csv_data = pd.read_csv(io.StringIO(content.decode('utf-8')))
        
        # Validate required columns
        required_columns = ['shuttle_id', 'route_type', 'direction', 'departure_time']
        missing_columns = [col for col in required_columns if col not in csv_data.columns]
        
        if missing_columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required columns: {missing_columns}"
            )
        
        imported_count = 0
        errors = []
        
        for index, row in csv_data.iterrows():
            try:
                # Create schedule
                schedule = ShuttleSchedule(
                    shuttle_id=row['shuttle_id'],
                    route_type=row['route_type'],
                    direction=row['direction'],
                    departure_time=pd.to_datetime(row['departure_time']).time(),
                    arrival_time=pd.to_datetime(row['arrival_time']).time() if pd.notna(row.get('arrival_time')) else None,
                    days_of_week=eval(row.get('days_of_week', '[1,2,3,4,5]')),  # Convert string to list
                    is_active=bool(row.get('is_active', True))
                )
                
                db.add(schedule)
                imported_count += 1
                
            except Exception as e:
                errors.append(f"Row {index + 1}: {str(e)}")
        
        if imported_count > 0:
            await db.commit()
        
        message = f"Successfully imported {imported_count} schedules"
        if errors:
            message += f". Errors: {'; '.join(errors[:5])}"  # Show first 5 errors
        
        return MessageResponse(message=message)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing CSV: {str(e)}"
        )

# Bulk update schedules
@router.put("/bulk-update-schedules", response_model=MessageResponse)
async def bulk_update_schedules(
    schedule_ids: List[UUID],
    updates: dict,
    db: AsyncSession = Depends(get_database_session),
    current_user: AdminUser = Depends(get_current_active_user)
):
    if not schedule_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No schedule IDs provided"
        )
    
    try:
        # Build update dict with only provided fields
        update_data = {}
        if "departure_time" in updates and updates["departure_time"]:
            from datetime import datetime
            update_data["departure_time"] = datetime.strptime(updates["departure_time"], "%H:%M:%S").time()
        if "arrival_time" in updates and updates["arrival_time"]:
            from datetime import datetime  
            update_data["arrival_time"] = datetime.strptime(updates["arrival_time"], "%H:%M:%S").time()
        if "is_active" in updates:
            update_data["is_active"] = updates["is_active"]
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid updates provided"
            )
        
        # Update all schedules with the provided IDs
        from sqlalchemy import update
        result = await db.execute(
            update(ShuttleSchedule)
            .where(ShuttleSchedule.id.in_(schedule_ids))
            .values(**update_data)
        )
        
        await db.commit()
        
        return MessageResponse(
            message=f"Successfully updated {result.rowcount} schedules"
        )
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating schedules: {str(e)}"
        )