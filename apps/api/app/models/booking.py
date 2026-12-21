
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from datetime import datetime
from database import Base

from sqlalchemy import DateTime, func







class Booking(Base):

    __tablename__="bookings"


    id:Mapped[int]= mapped_column(primary_key=True)
    
    event_id:Mapped[int]=mapped_column(ForeignKey("events.id"),nullable=False)

    quantity:Mapped[int]=mapped_column(nullable=False)

    status:Mapped[str]=mapped_column(nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())