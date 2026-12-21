from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import text
from database import engine

from datetime import datetime

from app.models.event_type import EventType
from fastapi import FastAPI, HTTPException
from sqlalchemy.exc import IntegrityError

import asyncio

app = FastAPI(title="ElectriSeati API")


expiration_task = None


@app.on_event("startup")
async def start_expiration_worker():

    global expiration_task

    expiration_task = asyncio.create_task(
        expiration_worker_loop()
    )

    print("Expiration background worker started")


@app.on_event("shutdown")
async def stop_expiration_worker():

    expiration_task.cancel()

    print("Expiration background worker stopped")



class CreateEvent(BaseModel):
    title: str
    description: str | None = None
    event_type: EventType
    category_id: int
    venue_id: int
    starts_at: datetime



class CreateVenue(BaseModel):

    name:str
    city_id:int



class CreateInventory(BaseModel):
      
      
      total_capacity:int

      
class UpdateInventory(BaseModel):

         total_capacity:int


class CreateBooking(BaseModel):

    quantity:int


@app.get("/health")
async def healthcheck():
     async with engine.connect() as connection:
          result = await connection.execute(text("SELECT 1"))
          return {"status":"ok","database":result.scalar()}



class CategoryCreate(BaseModel):
    name: str

@app.get("/categories")
async def GetCategories():
     async with engine.connect() as connection:
          result = await connection.execute (

               text("SELECT id ,name FROM categories ORDER BY id")
          )
          categories =[
              {

               "id":row.id,
               "name":row.name,
              }
              for row in result

          ]

          return {

               "categories":categories
          }


@app.post("/categories")
async def create_category(category: CategoryCreate):
    async with engine.begin() as connection:
        result = await connection.execute(
            text(
                "INSERT INTO categories (name) "
                "VALUES (:name) "
                "RETURNING id, name"
            ),
            {"name": category.name},
        )

        new_category = result.fetchone()

        return {
            "id": new_category.id,
            "name": new_category.name,
        }



@app.post("/events")

async def Create_Events(event:CreateEvent):
    async with engine.begin() as connection:

        # Check for valid Category
        
        result= await connection.execute(

           text("""
            
            SELECT id FROM categories WHERE id = :category_id
           
           
           
           """),

              {"category_id":event.category_id}


        )
        category = result.fetchone()

        if category is None:
           raise HTTPException(
           status_code=404,
           detail="Category not found"
        )


            # Check for valid  venue
        result = await connection.execute(

            text("""
            
              SELECT id FROM venues WHERE id = :venue_id
             
            
             """),
                { "venue_id":event.venue_id } 

        )
        

        venue_data = result.fetchone()

        if venue_data is None:
             raise HTTPException(
           status_code=404,
           detail="Venue not found"
        )

             # check for exsisting event

        result = await connection.execute(

                text("""
                 
                     SELECT id FROM events WHERE venue_id=:venue_id AND DATE(starts_at) = DATE(:starts_at)
                 
                 
                 
                 """),{"venue_id":event.venue_id,
                       "starts_at":event.starts_at
                 }

         )


        existing_event= result.fetchone()



        if existing_event is not None:
          raise HTTPException(
          status_code=409,
          detail="Venue already has an event on this date"
    )




     

        result= await connection.execute(

            text("""
            INSERT INTO events (title,description,event_type,category_id,venue_id,starts_at,created_at)
            
            VALUES
             (:title, :description ,:event_type, :category_id, :venue_id, :starts_at,CURRENT_TIMESTAMP)
             RETURNING id, title, description, event_type, category_id , venue_id,starts_at,created_at
            
            
            """),

            {
               "title":event.title,
               "description":event.description,
               "event_type":event.event_type.value,
               "category_id":event.category_id,
               "venue_id":event.venue_id,
               "starts_at":event.starts_at,
               
               



            }
        )
        
        new_event= result.fetchone()

        return {

           "id":new_event.id,
           "title":new_event.title,
           "description":new_event.description,
           "event_type":new_event.event_type,
           "category_id":new_event.category_id,
           "venue_id":new_event.venue_id,
           "starts_at":new_event.starts_at,
           "created_at":new_event.created_at,

        }





@app.get("/events")
async def get_events():

    async with engine.connect() as connection:

        result = await connection.execute(

            text( """
            
            
            
            SELECT id,title,description,event_type,category_id,venue_id,starts_at,created_at FROM events ORDER BY id
            
            
            
            
            
             """)
        )

        events = [

            {
               
                "id":row.id,
                "title":row.title,
                "description":row.description,
                "event_type":row.event_type,
                "category_id":row.category_id,
                "venue_id":row.venue_id,
                "starts_at":row.starts_at,
                "created_at":row.created_at,



            }

            for row in result
        ]

        return {

             "events":events
        }
         

@app.get("/events/{event_id}")
async def get_event(event_id: int):

    async with engine.connect() as connection:

        result = await connection.execute(
            text(
                """
                SELECT
                    id,
                    title,
                    description,
                    event_type,
                    category_id,
                    venue,
                    starts_at,
                    created_at
                FROM events
                WHERE id = :event_id
                """
            ),
            {"event_id": event_id}
        )

        event = result.fetchone()

       
        if event is None:
           raise HTTPException(
                status_code=404,
                detail="Event not found"
          )    

  
        return {
            "id": event.id,
            "title": event.title,
            "description": event.description,
            "event_type": event.event_type,
            "category_id": event.category_id,
            "venue": event.venue,
            "starts_at": event.starts_at,
            "created_at": event.created_at,
        }



@app.put("/events/{event_id}")
async def update_event(event_id:int,event:CreateEvent):
    async with engine.begin() as connection:

         # Check if event exsist

        result = await connection.execute(

           text( """

                SELECT id FROM events WHERE id = :event_id



           """),

              { "event_id":event_id}

       

        )

        exsisting_event = result.fetchone()

        if exsisting_event is None:
           raise HTTPException(
                status_code= 404,
                detail="Event not found"
           )


               #Check if Category exsist
        result= await connection.execute(

            text("""
            
                SELECT id FROM categories WHERE id =:category_id
            
            
            
            """),

            {"category_id":event.category_id}


            )


        
        category = result.fetchone()

        if category is None:

                raise HTTPException(
                 status_code= 404,
                 detail="Category  not found"
           )




        result = await connection.execute(

                   text("""
                   
                        SELECT id FROM events WHERE venue_id = :venue_id AND DATE(starts_at) = DATE(:starts_at)

                        AND id !=:event_id

                   
                   
                   
                   
                   """),{


                            "venue_id":event.venue_id,
                            "starts_at":event.starts_at,
                            "event_id":event_id
                   }





         )


        clashing_events= result.fetchone()



        if clashing_events is not None:
                  raise HTTPException(
                 status_code= 404,
                 detail="Venue  already has an event on this date"
           )




        
        result = await connection.execute(
                   
           text("""

                   UPDATE events 
                   SET
                       title = :title,
                       description = :description,
                       event_type = :event_type,
                       category_id = :category_id,
                       venue_id= :venue_id,
                       starts_at = :starts_at
                    WHERE id = :event_id

                    RETURNING 

                           id,
                           title,
                           description,
                           event_type,
                           category_id,
                           venue_id,
                           starts_at,
                           created_at



                   """),

    

        {
           
           "event_id" :event_id,
           "title":event.title,
           "description":event.description,
           "event_type":event.event_type.value,
           "category_id":event.category_id,
           "venue_id":event.venue_id,
           "starts_at":event.starts_at,


 
        })
        
        updated_event =result.fetchone()

        

        return{

             "id":updated_event.id,
             "title":updated_event.title,
             "description":updated_event.description,
             "event_type":updated_event.event_type,
             "category_id":updated_event.category_id,
             "venue_id":updated_event.venue_id,
             "starts_at":updated_event.starts_at,
             "created_at":updated_event.created_at,
        


        }

@app.delete("/events/{event_id}")

async def delete_event(event_id:int):

    async with engine.begin() as connection:

        # Check if event exsist

        result = await connection.execute(


            text("""
            


                   SELECT id FROM events WHERE id = :event_id

  
            
            
            
            
            """),


               {"event_id" : event_id}

        )

        event_to_be_deleted = result.fetchone() 


        if event_to_be_deleted is None:

                raise HTTPException(
                status_code= 404,
                detail="Event not found"
           )

           # Deleting the event
        
        result = await connection.execute(
               
               text("""
               

                     DELETE FROM events WHERE id=:event_id
               
               
               
               
               """),
                  
                {"event_id" : event_id}

                  
           

        )

        return {
            "message":"Event deleted Successfully"
        }





@app.post("/venues")
async def create_venue(venue: CreateVenue):

    async with engine.begin() as connection:

        # 1. Check if city exists
        city_result = await connection.execute(
            text("""
                SELECT id
                FROM cities
                WHERE id = :city_id
            """),
            {
                "city_id": venue.city_id
            }
        )

        city = city_result.fetchone()

        if city is None:
            raise HTTPException(
                status_code=404,
                detail="City does not exist"
            )

        # 2. Check if venue already exists in this city
        result = await connection.execute(
            text("""
                SELECT id
                FROM venues
                WHERE LOWER(name) = LOWER(:venue_name)
                AND city_id = :venue_city_id
            """),
            {
                "venue_name": venue.name,
                "venue_city_id": venue.city_id
            }
        )

        new_data = result.fetchone()

        if new_data is not None:
            raise HTTPException(
                status_code=409,
                detail="Venue already exists"
            )

        # 3. Create venue
        result = await connection.execute(
            text("""
                INSERT INTO venues (name, city_id)
                VALUES (:name, :city_id)
                RETURNING id, name, city_id
            """),
            {
                "name": venue.name,
                "city_id": venue.city_id
            }
        )

        new_venue = result.fetchone()

        return {
            "id": new_venue.id,
            "name": new_venue.name,
            "city_id": new_venue.city_id
        }



@app.get("/venues")

async def show_venues():

    async with engine.connect() as connection:

        result = await connection.execute(


            text("""
                  SELECT id,name,city_id FROM venues 
                    
            
            """)

               

               
        )

        venues = [
            {
               "id":row.id,
               "name":row.name,
               "city_id":row.city_id

            }

            for row in result
        ]

        return venues



@app.get("/venues/{venue_id}")

async def Show_event(venue_id:int):

    async with engine.connect() as connection:

        result = await connection.execute(

                text("""
                SELECT id,name,location FROM venues WHERE id =:venue_id
                """),{"venue_id":venue_id}




        )


        venue_data= result.fetchone()



        if venue_data is None:
                raise HTTPException(
                status_code= 404,
                detail="Venue not found"
           )


        return {

            "id":venue_data.id,
            "name":venue_data.name,
            "location":venue_data.location
        }





@app.put("/venues/{venue_id}")

async def Update_venue(venue_id:int ,venue:CreateVenue):

    async with engine.begin() as connection:

      

        result = await connection.execute(


              text (""" 
              
                       SELECT id from venues WHERE id = :venue_id
              
              
              
              
              
              """),{"venue_id":venue_id}





        )


        venue_data= result.fetchone()


        if venue_data is None:

              raise HTTPException(
                status_code= 404,
                detail="Venue not found"
           )


            # Check if city exsist

        result = await connection.execute(

            text("""
             SELECT id FROM cities WHERE id = :city_id
            
            
             """),{"city_id":venue.city_id}

           )

        city = result.fetchone()


        if city is None:


              raise HTTPException(
                status_code=404,
                detail="City not found"
            )
        

        result = await connection.execute(

                   text(""" 
                   
                   SELECT id FROM venues WHERE LOWER(name) = LOWER (:name) AND  city_id = :city_id AND id!=:venue_id
                   
                   
                   """),{
                           "name":venue.name, 
                          "city_id":venue.city_id,
                          "venue_id":venue_id

                   }

        ) 

        duplicate = result.fetchone()

        if duplicate is not None:

              raise HTTPException(
                status_code=409,
                detail="Venue already exists in this city"
            )


    try:

        
     async with engine.begin() as connection:

        result = await connection.execute(


             text(""" 
             
                    UPDATE venues 
                SET

                     
                     name=:name,
                     city_id=:city_id

                WHERE id=:venue_id


                RETURNING 

                         id,
                         name,
                         city_id

             
             
             
             
             """),

                {
                   "venue_id":venue_id,
                   "name":venue.name,
                   "city_id":venue.city_id

                }


           )


        updated_venue= result.fetchone()


    except IntegrityError:
     raise HTTPException(
        status_code=409,
        detail="A venue with this name and location already exists"
    )

    return {



                 "id":updated_venue.id,
                 "name":updated_venue.name,
                 "city_id":updated_venue.city_id
        }







@app.delete("/venues/{venue_id}")

async def delete_venue(venue_id:int):

    async with engine.begin() as connection:


               # Check if venue exsist
        

        result = await connection.execute(
            
               text(""" 
               
                       SELECT id FROM venues WHERE id = :venue_id
               
               
               
               """)  ,{"venue_id":venue_id}



        )



        venue= result.fetchone()


        if venue is None:
            raise HTTPException(
                status_code= 404,
                detail="Venue not found"
           )

            # Deleting the venue
        
        try:
        
         async with engine.begin() as conection:
          await connection.execute(

                text("DELETE FROM venues WHERE id= :venue_id "),

                {"venue_id":venue_id}


        )
        
        except IntegrityError:

         raise HTTPException(
            status_code=409,
            detail="Cannot delete venue because it is being used by one or more events"
        )


        return {

            "message":"Venue deleted Successfully"
        }
        
        
@app.post("/events/{event_id}/inventory")
async def add_inventory(
    event_id: int,
    Inventory: CreateInventory
):

    async with engine.begin() as connection:

        # Check for event

        result = await connection.execute(
            text("""
                SELECT id, event_type
                FROM events
                WHERE id = :event_id
            """),
            {
                "event_id": event_id
            }
        )

        event_data = result.fetchone()

        if event_data is None:
            raise HTTPException(
                status_code=404,
                detail="Event is not found"
            )

        # Check event type

        if event_data.event_type != "CAPACITY":
            raise HTTPException(
                status_code=400,
                detail="Inventory can only be created for CAPACITY events"
            )

        
        # Check whether inventory already exists

         
        result  = await connection.execute(



            text("""
            
                   SELECT id from inventories WHERE event_id=:event_id
            
            
            """),{"event_id":event_id}
        )

        inventory= result.fetchone()

        if inventory is not None:
             raise HTTPException(
                status_code=409,
                detail="Inventory already exsists"
            )






        
        # Validate total_capacity
        

        if Inventory.total_capacity <=0:

             
             raise HTTPException(
                status_code=400,
                detail="Inventory capacity must be greater than 0 "
            )



        # Then:
        # INSERT inventory


        result = await connection.execute(
         text("""
         
                INSERT INTO inventories(event_id, total_capacity, sold_quantity, locked_quantity)
                 VALUES(:event_id,:total_capacity, 0, 0) 

                 RETURNING id,total_capacity
         
         """),{"event_id":event_id,"total_capacity":Inventory.total_capacity} 

        )


@app.get("/events/{event_id}/inventory")
async def get_inventory(event_id: int):

    async with engine.connect() as connection:

        # 1. Check event
        result = await connection.execute(
            text("""
                SELECT id
                FROM events
                WHERE id = :event_id
            """),
            {"event_id": event_id}
        )

        event = result.fetchone()

        if event is None:
            raise HTTPException(
                status_code=404,
                detail="Event does not exist"
            )

        # 2. Get inventory
        result = await connection.execute(
            text("""
                SELECT id, event_id, total_capacity,
                       sold_quantity, locked_quantity
                FROM inventories
                WHERE event_id = :event_id
            """),
            {"event_id": event_id}
        )

        inventory = result.fetchone()

        if inventory is None:
            raise HTTPException(
                status_code=404,
                detail="Inventory does not exist"
            )

        # 3. Return inventory
        return {
            "id": inventory.id,
            "event_id": inventory.event_id,
            "total_capacity": inventory.total_capacity,
            "sold_quantity": inventory.sold_quantity,
            "locked_quantity": inventory.locked_quantity
        }


@app.put("/events/{event_id}/bookings")

async def update_inventory(event_id:int ,inventory:UpdateInventory):

    async with engine.begin() as connection:



   
        result = await connection.execute(

               text("""
               
               
               SELECT id FROM events WHERE id=:event_id
               
               
               """),{"event_id":event_id}
       

        )

        event = result.fetchone()

        if event is None:

              raise HTTPException(
                status_code=404,
                detail="Event does not exist"
            )

        
        result= await conection.execute(

             text("""
             
                  SELECT id FROM inventories WHERE event_id = :event_id             
             """),{"event_id":event_id}

        )

        exsisting_inventory= result.fetchone()


        if exsisting_inventory is None:

               raise HTTPException(
                status_code=404,
                detail="Inventory does not exist"
            )


        if inventory.total_capacity <= 0:
             raise HTTPException(
        status_code=400,
        detail="Total capacity must be greater than zero"
    )




      


        result = await connection.execute(

            text("""
            
            SELECT sold_quantity , locked_quantity FROM inventories WHERE event_id = :event_id
            
            
            """),{"event_id":event_id}

        )


        quantity = result.fetchone()

        if inventory.total_capacity < quantity.sold_quantity + quantity.locked_quantity:
                    raise HTTPException(
                status_code=409,
                detail="Total capacity cannot be less than sold quantity and locked quantity combined "
            )


        result = await connection.execute(
         
         text("""
         
               UPDATE inventories SET total_capacity =:total_capacity 

               WHERE event_id = :event_id
                RETURNING id,event_id, total_capacity ,sold_quantity, locked_quantity
         
         """),{"event_id":event_id,"total_capacity":inventory.total_capacity}


)
        

        inventory_data = result.fetchone()

        return {

                 "id" : inventory_data.id,
                 "event_id": inventory_data.event_id,
                 "total_capacity": inventory_data.total_capacity,
                 "sold_quantity": inventory_data.sold_quantity,
                 "locked_quantity": inventory_data.locked_quantity,
        }




@app.post("/events/{event_id}/bookings")

async def create_booking(event_id:int,quantity:int):


    async with engine.begin() as connection:


        result = await connection.execute(
       
         text("""
         
           SELECT id ,event_type FROM events WHERE id=:event_id
         
         """),{"event_id":event_id}



        )

        event= result.fetchone()

        if event is None:
           raise HTTPException(
        status_code=404,
        detail="Event does not exsist"
    )



        if event.event_type != "CAPACITY":
                 raise HTTPException(
        status_code=400,
        detail="This endpoint only supports capacity-based events"
    )

        result =  await connection.execute(

             text("""
             
             SELECT id ,total_capacity,sold_quantity,locked_quantity FROM inventories
              WHERE event_id =:event_id 

             
             
             """),{"event_id":event_id}
    )


        inventory= result.fetchone()


        if inventory is None:

               raise HTTPException(
        status_code=404,
        detail="Inventory does not exsist"
    )

        if quantity <= 0 :
        
               raise HTTPException(
        status_code=400,
        detail="quantity should not be less than 1 "
    )


        if quantity > inventory.total_capacity :
                  raise HTTPException(
        status_code=400,
        detail="quantity should not be more  than Maximum Capacity  "
    )

             

        available = inventory.total_capacity - inventory.sold_quantity - inventory.locked_quantity

        if quantity > available :


                   raise HTTPException(
        status_code=409,
        detail="quantity excides available ticket limit"
    )


    


        result = await connection.execute(
    
                text("""
                
                  INSERT INTO bookings(quantity,event_id ,status,created_at)

                  VALUES (:quantity,:event_id,:status,CURRENT_TIMESTAMP)

                  RETURNING id,event_id,quantity,status,created_at
                
                """),{"quantity":quantity,
                "event_id":event_id,
                "status":"PENDING",
                
            }
        
        
)


        booking = result.fetchone()

        result =  await connection.execute(

             text("""
             
             
             UPDATE inventories 

             SET locked_quantity = locked_quantity + :quantity 

             WHERE event_id = :event_id 


             
             """),{"event_id":event_id,"quantity":quantity}
    )
      

    
        result = await connection.execute(
    text("""
        SELECT
            event_id,
            total_capacity,
            sold_quantity,
            locked_quantity,
            total_capacity - sold_quantity - locked_quantity
                AS available_quantity
        FROM inventories
        WHERE event_id = :event_id
    """),
    {"event_id": event_id}
)

        inventory = result.fetchone()


        return {
    "booking": {
        "id": booking.id,
        "event_id": booking.event_id,
        "quantity": booking.quantity,
        "status": booking.status,
        "created_at": booking.created_at
    },
    "inventory": {
        "total_capacity": inventory.total_capacity,
        "sold_quantity": inventory.sold_quantity,
        "locked_quantity": inventory.locked_quantity,
        "available_quantity": inventory.available_quantity
    }
}


@app.post("/bookings/{booking_id}/confirm")
async def confirm_booking(booking_id: int):

    booking_expired = False

    async with engine.begin() as connection:

        result = await connection.execute(
            text("""
                SELECT
                    id,
                    event_id,
                    quantity,
                    status,
                    created_at,
                    CURRENT_TIMESTAMP >= created_at + INTERVAL '7 minutes'
                        AS is_expired
                FROM bookings
                WHERE id = :booking_id
                FOR UPDATE
            """),
            {"booking_id": booking_id}
        )

        booking = result.fetchone()

        if booking is None:
            raise HTTPException(
                status_code=404,
                detail="Booking does not exist"
            )

        if booking.status == "CONFIRMED":
            raise HTTPException(
                status_code=409,
                detail="The booking is already confirmed"
            )

        if booking.status != "PENDING":
            raise HTTPException(
                status_code=409,
                detail="Only pending bookings can be confirmed"
            )

        # Expiration branch
        if booking.is_expired:

            # Get inventory and lock its row
            result = await connection.execute(
                text("""
                    SELECT
                        event_id,
                        total_capacity,
                        sold_quantity,
                        locked_quantity
                    FROM inventories
                    WHERE event_id = :event_id
                    FOR UPDATE
                """),
                {"event_id": booking.event_id}
            )

            expired_inventory = result.fetchone()

            if expired_inventory is None:
                raise HTTPException(
                    status_code=404,
                    detail="Inventory does not exist"
                )

            if expired_inventory.locked_quantity < booking.quantity:
                raise HTTPException(
                    status_code=409,
                    detail="Insufficient locked quantity to expire booking"
                )

            # Release locked inventory
            result = await connection.execute(
                text("""
                    UPDATE inventories
                    SET locked_quantity = locked_quantity - :quantity
                    WHERE event_id = :event_id
                      AND locked_quantity >= :quantity
                    RETURNING
                        event_id,
                        total_capacity,
                        sold_quantity,
                        locked_quantity
                """),
                {
                    "quantity": booking.quantity,
                    "event_id": booking.event_id
                }
            )

            expired_inventory = result.fetchone()

            if expired_inventory is None:
                raise HTTPException(
                    status_code=409,
                    detail="Unable to release locked inventory"
                )

            # Mark booking as EXPIRED
            result = await connection.execute(
                text("""
                    UPDATE bookings
                    SET status = :status
                    WHERE id = :booking_id
                      AND status = 'PENDING'
                    RETURNING id, event_id, quantity, status, created_at
                """),
                {
                    "status": "EXPIRED",
                    "booking_id": booking_id
                }
            )

            expired_booking = result.fetchone()

            if expired_booking is None:
                raise HTTPException(
                    status_code=409,
                    detail="Unable to expire booking"
                )

            booking_expired = True

        # Normal confirmation branch
        else:

            # Check whether inventory exists and lock its row
            result = await connection.execute(
                text("""
                    SELECT
                        event_id,
                        total_capacity,
                        sold_quantity,
                        locked_quantity
                    FROM inventories
                    WHERE event_id = :event_id
                    FOR UPDATE
                """),
                {"event_id": booking.event_id}
            )

            locked = result.fetchone()

            if locked is None:
                raise HTTPException(
                    status_code=404,
                    detail="Inventory does not exist"
                )

            if locked.locked_quantity < booking.quantity:
                raise HTTPException(
                    status_code=409,
                    detail="Quantity cannot be greater than locked_quantity"
                )

            # Update inventory
            result = await connection.execute(
                text("""
                    UPDATE inventories
                    SET
                        locked_quantity = locked_quantity - :quantity,
                        sold_quantity = sold_quantity + :quantity
                    WHERE event_id = :event_id
                      AND locked_quantity >= :quantity
                    RETURNING
                        event_id,
                        total_capacity,
                        sold_quantity,
                        locked_quantity
                """),
                {
                    "quantity": booking.quantity,
                    "event_id": booking.event_id
                }
            )

            updated_inventory = result.fetchone()

            if updated_inventory is None:
                raise HTTPException(
                    status_code=409,
                    detail="Unable to update inventory"
                )

            # Update booking
            result = await connection.execute(
                text("""
                    UPDATE bookings
                    SET status = :status
                    WHERE id = :booking_id
                    RETURNING id, event_id, quantity, status, created_at
                """),
                {
                    "status": "CONFIRMED",
                    "booking_id": booking_id
                }
            )

            updated_booking = result.fetchone()

            if updated_booking is None:
                raise HTTPException(
                    status_code=409,
                    detail="Unable to update booking"
                )

    # This is OUTSIDE the transaction.
    # Expiration changes have already committed.
    if booking_expired:
        raise HTTPException(
            status_code=409,
            detail="Booking has expired; tickets were released"
        )

    return {
        "booking": {
            "id": updated_booking.id,
            "event_id": updated_booking.event_id,
            "quantity": updated_booking.quantity,
            "status": updated_booking.status,
            "created_at": updated_booking.created_at,
        },
        "inventory": {
            "event_id": updated_inventory.event_id,
            "total_capacity": updated_inventory.total_capacity,
            "sold_quantity": updated_inventory.sold_quantity,
            "locked_quantity": updated_inventory.locked_quantity,
            "available_quantity": (
                updated_inventory.total_capacity
                - updated_inventory.sold_quantity
                - updated_inventory.locked_quantity
            ),
        },
    }


@app.post("/bookings/{booking_id}/fail")

async def fail_booking(booking_id:int):

    async with engine.begin() as connection:


        result = await connection.execute(

               text("""
               
               SELECT id,event_id ,quantity ,status ,created_at FROM bookings 

               WHERE id = :booking_id

               FOR UPDATE
               
               
               """),{"booking_id":booking_id}


        )


        booking = result.fetchone()


        if booking is None:

                raise HTTPException(
        status_code=404,
        detail="Booking not found"
    )


        if booking.status != "PENDING":

            raise HTTPException(
        status_code=409,
        detail="Booking   has already been CONFIRMED  or FAILED "
    )





        result = await connection.execute(

        text("""
        
                 SELECT id,locked_quantity FROM inventories 

                 WHERE event_id = :event_id

                 FOR UPDATE
        
        
        """),{"event_id": booking.event_id}
    )


        inventory= result.fetchone()

        if inventory is None:
                    raise HTTPException(
        status_code=409,
        detail="Inventory not found "
    )


        if inventory.locked_quantity < booking.quantity:

                    raise HTTPException(
        status_code=409,
        detail="locked quantity is less than quantity"
    )


        result=  await connection.execute(

         text("""
        
               UPDATE inventories SET locked_quantity = locked_quantity -:quantity
               

                WHERE event_id = :event_id
               AND locked_quantity >= :quantity
               RETURNING id, event_id, total_capacity, sold_quantity, locked_quantity
        
        
        """),{"event_id":booking.event_id,
               "quantity":booking.quantity
        
        
        }
    )
        failed_inventory =result.fetchone()


        if failed_inventory is None:

            
                    raise HTTPException(
        status_code=409,
        detail="Unable to update the inventory"
    )

        available_quantity = (
           failed_inventory.total_capacity -failed_inventory.sold_quantity
            -failed_inventory.locked_quantity
)


        
        result = await connection.execute(

          text("""
          
                UPDATE bookings SET status = 'FAILED'

                WHERE id = :booking_id

                RETURNING id, event_id, quantity, status,created_at
          
          
          """),{"booking_id":booking_id}



    )


        failed_booking = result.fetchone()


        if failed_booking is None :

                    raise HTTPException(
        status_code=409,
        detail="Unable to update the Booking"
    )
        

        return {
       
         "booking":{

             "id":failed_booking.id,
             "event_id":failed_booking.event_id,
             "quantity":failed_booking.quantity,
             "status":failed_booking.status,


         },


         "inventory":{
                    
                    "id": failed_inventory.id,
                    "event_id":failed_inventory.event_id,
                    "total_capacity":failed_inventory.total_capacity,
                     "locked_quantity":failed_inventory.locked_quantity,
                     "sold_quantity":failed_inventory.sold_quantity,
                     "available_quantity":available_quantity

 }

    }


async def expire_pending_bookings():

    async with engine.begin() as connection:


         
        # Lock the inventory row
        
        result = await connection.execute(
            text("""
                SELECT
                    id,
                    event_id,
                    quantity,
                    status,
                    created_at
                FROM bookings
                WHERE status = 'PENDING'
                  AND CURRENT_TIMESTAMP >= created_at + INTERVAL '7 minutes'
                ORDER BY created_at
                LIMIT 50
                FOR UPDATE SKIP LOCKED
            """)
        )

        expired_bookings = result.fetchall()
        
        for booking in expired_bookings:

            result = await connection.execute(
                text("""
                    SELECT event_id, total_capacity, sold_quantity, locked_quantity
                    FROM inventories
                    WHERE event_id = :event_id
                    FOR UPDATE
                """),
                {"event_id": booking.event_id}
            )

            inventory = result.fetchone()

            if inventory is None:
                raise RuntimeError(
                    f"Inventory not found for event {booking.event_id}"
                )

            # Release inventory only if enough tickets are locked
            if inventory.locked_quantity >= booking.quantity:

                result = await connection.execute(
                    text("""
                        UPDATE inventories
                        SET locked_quantity = locked_quantity - :quantity
                        WHERE event_id = :event_id
                          AND locked_quantity >= :quantity
                        RETURNING event_id
                    """),
                    {
                        "quantity": booking.quantity,
                        "event_id": booking.event_id
                    }
                )

                released_inventory = result.fetchone()

                if released_inventory is None:
                    raise RuntimeError(
                        f"Unable to release inventory for booking {booking.id}"
                    )

            else:
                print(
                    f"WARNING: Booking {booking.id} has insufficient locked inventory. "
                    f"Expected {booking.quantity}, found {inventory.locked_quantity}. "
                    "Marking it expired without releasing inventory."
                )

            # Mark each booking as expired
            result = await connection.execute(
                text("""
                    UPDATE bookings
                    SET status = 'EXPIRED'
                    WHERE id = :booking_id
                      AND status = 'PENDING'
                    RETURNING id
                """),
                {"booking_id": booking.id}
            )

            expired_booking = result.fetchone()

            if expired_booking is None:
                raise RuntimeError(
                    f"Unable to expire booking {booking.id}"
                )
                
                
            if expired_booking :
                
             print(f"Successfully expired and released {len(expired_bookings)} bookings")
         
        
        
        
            
async def expiration_worker_loop():

    while True:

        try:
            await expire_pending_bookings()

        except Exception as e:
            print(f"Expiration worker error: {e}")

        await asyncio.sleep(30)




@app.post("/admin/expire-bookings")
async def run_expiration_worker():

    await expire_pending_bookings()

    return {
        "message": "Expiration worker executed"
    }









                

  



        












  




        


        


        





