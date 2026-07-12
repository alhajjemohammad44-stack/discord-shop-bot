import aiosqlite
from config import DATABASE_PATH

class Database:
    def __init__(self):
        self.db_path = DATABASE_PATH
        self.conn = None
    
    async def connect(self):
        """Connect to database"""
        self.conn = await aiosqlite.connect(self.db_path)
        self.conn.row_factory = aiosqlite.Row
        await self.create_tables()
    
    async def disconnect(self):
        """Disconnect from database"""
        if self.conn:
            await self.conn.close()
    
    async def create_tables(self):
        """Create all tables"""
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                category TEXT NOT NULL,
                price REAL NOT NULL,
                stock INTEGER DEFAULT 0,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER DEFAULT 1,
                total_price REAL NOT NULL,
                status TEXT DEFAULT 'pending',
                payment_method TEXT,
                admin_notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        ''')
        
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES orders(order_id)
            )
        ''')
        
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                total_spent REAL DEFAULT 0,
                total_orders INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE NOT NULL,
                channel_id INTEGER UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                product_id INTEGER,
                status TEXT DEFAULT 'open',
                claimed_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                guild_id INTEGER NOT NULL,
                key TEXT NOT NULL,
                value TEXT,
                PRIMARY KEY (guild_id, key)
            )
        ''')
        
        await self.conn.commit()
    
    # Products
    async def add_product(self, name, description, category, price, stock=0):
        cursor = await self.conn.execute(
            '''INSERT INTO products (name, description, category, price, stock)
               VALUES (?, ?, ?, ?, ?)''',
            (name, description, category, price, stock)
        )
        await self.conn.commit()
        return cursor.lastrowid
    
    async def get_product(self, product_id):
        async with self.conn.execute(
            'SELECT * FROM products WHERE id = ?', (product_id,)
        ) as cursor:
            return await cursor.fetchone()
    
    async def get_products(self, category=None, active_only=True):
        if category:
            query = 'SELECT * FROM products WHERE category = ?'
            params = (category,)
        else:
            query = 'SELECT * FROM products'
            params = ()
        
        if active_only:
            query += ' AND is_active = 1' if 'WHERE' in query else ' WHERE is_active = 1'
        
        async with self.conn.execute(query, params) as cursor:
            return await cursor.fetchall()
    
    async def update_product(self, product_id, **kwargs):
        allowed_fields = ['name', 'description', 'category', 'price', 'stock', 'is_active']
        updates = []
        values = []
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f'{field} = ?')
                values.append(value)
        
        if updates:
            updates.append('updated_at = CURRENT_TIMESTAMP')
            values.append(product_id)
            await self.conn.execute(
                f'UPDATE products SET {", ".join(updates)} WHERE id = ?',
                values
            )
            await self.conn.commit()
            return True
        return False
    
    async def delete_product(self, product_id):
        await self.conn.execute(
            'UPDATE products SET is_active = 0 WHERE id = ?', (product_id,)
        )
        await self.conn.commit()
        return True
    
    # Orders
    async def create_order(self, order_id, user_id, product_id, quantity, total_price, payment_method=None):
        cursor = await self.conn.execute(
            '''INSERT INTO orders (order_id, user_id, product_id, quantity, total_price, payment_method)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (order_id, user_id, product_id, quantity, total_price, payment_method)
        )
        await self.conn.commit()
        return cursor.lastrowid
    
    async def get_order(self, order_id):
        async with self.conn.execute(
            '''SELECT o.*, p.name as product_name, p.category 
               FROM orders o 
               JOIN products p ON o.product_id = p.id 
               WHERE o.order_id = ?''',
            (order_id,)
        ) as cursor:
            return await cursor.fetchone()
    
    async def get_user_orders(self, user_id):
        async with self.conn.execute(
            '''SELECT o.*, p.name as product_name 
               FROM orders o 
               JOIN products p ON o.product_id = p.id 
               WHERE o.user_id = ? 
               ORDER BY o.created_at DESC''',
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()
    
    async def get_all_orders(self, status=None):
        if status:
            query = '''SELECT o.*, p.name as product_name, u.username 
                      FROM orders o 
                      JOIN products p ON o.product_id = p.id 
                      LEFT JOIN users u ON o.user_id = u.user_id
                      WHERE o.status = ?
                      ORDER BY o.created_at DESC'''
            params = (status,)
        else:
            query = '''SELECT o.*, p.name as product_name, u.username 
                      FROM orders o 
                      JOIN products p ON o.product_id = p.id 
                      LEFT JOIN users u ON o.user_id = u.user_id
                      ORDER BY o.created_at DESC'''
            params = ()
        
        async with self.conn.execute(query, params) as cursor:
            return await cursor.fetchall()
    
    async def update_order_status(self, order_id, status, admin_notes=None):
        if admin_notes:
            await self.conn.execute(
                'UPDATE orders SET status = ?, admin_notes = ?, updated_at = CURRENT_TIMESTAMP WHERE order_id = ?',
                (status, admin_notes, order_id)
            )
        else:
            await self.conn.execute(
                'UPDATE orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE order_id = ?',
                (status, order_id)
            )
        await self.conn.commit()
        return True
    
    async def get_pending_orders(self):
        async with self.conn.execute(
            '''SELECT o.*, p.name as product_name 
               FROM orders o 
               JOIN products p ON o.product_id = p.id 
               WHERE o.status = 'pending' 
               ORDER BY o.created_at ASC'''
        ) as cursor:
            return await cursor.fetchall()
    
    # Transactions
    async def add_transaction(self, order_id, type_, amount, description=None):
        cursor = await self.conn.execute(
            'INSERT INTO transactions (order_id, type, amount, description) VALUES (?, ?, ?, ?)',
            (order_id, type_, amount, description)
        )
        await self.conn.commit()
        return cursor.lastrowid
    
    async def get_transactions(self, start_date=None, end_date=None):
        query = 'SELECT * FROM transactions'
        params = []
        
        if start_date:
            query += ' WHERE created_at >= ?'
            params.append(start_date)
        
        if end_date:
            query += ' AND created_at <= ?' if params else ' WHERE created_at <= ?'
            params.append(end_date)
        
        async with self.conn.execute(query, params) as cursor:
            return await cursor.fetchall()
    
    async def get_finance_summary(self, days=30):
        query = '''
            SELECT 
                COUNT(*) as total_orders,
                SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled,
                SUM(CASE WHEN status = 'delivered' THEN total_price ELSE 0 END) as revenue
            FROM orders
            WHERE created_at >= datetime('now', ?)
        '''
        async with self.conn.execute(query, (f'-{days} days',)) as cursor:
            return await cursor.fetchone()
    
    # Users
    async def add_or_update_user(self, user_id, username):
        await self.conn.execute(
            '''INSERT INTO users (user_id, username) VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET username = ?''',
            (user_id, username, username)
        )
        await self.conn.commit()
    
    async def update_user_stats(self, user_id, amount):
        await self.conn.execute(
            '''UPDATE users 
               SET total_spent = total_spent + ?, total_orders = total_orders + 1 
               WHERE user_id = ?''',
            (amount, user_id)
        )
        await self.conn.commit()
    
    async def get_user(self, user_id):
        async with self.conn.execute(
            'SELECT * FROM users WHERE user_id = ?', (user_id,)
        ) as cursor:
            return await cursor.fetchone()
    
    async def get_top_buyers(self, limit=10):
        async with self.conn.execute(
            'SELECT * FROM users ORDER BY total_spent DESC LIMIT ?',
            (limit,)
        ) as cursor:
            return await cursor.fetchall()
    
    async def get_top_products(self, limit=10):
        query = '''
            SELECT p.name, COUNT(o.id) as sales, SUM(o.total_price) as revenue
            FROM products p
            JOIN orders o ON p.id = o.product_id
            WHERE o.status = 'delivered'
            GROUP BY p.id
            ORDER BY revenue DESC
            LIMIT ?
        '''
        async with self.conn.execute(query, (limit,)) as cursor:
            return await cursor.fetchall()
    
    # Tickets
    async def create_ticket(self, ticket_id, channel_id, user_id):
        cursor = await self.conn.execute(
            'INSERT INTO tickets (ticket_id, channel_id, user_id) VALUES (?, ?, ?)',
            (ticket_id, channel_id, user_id)
        )
        await self.conn.commit()
        return cursor.lastrowid
    
    async def get_ticket(self, ticket_id):
        async with self.conn.execute(
            'SELECT * FROM tickets WHERE ticket_id = ?', (ticket_id,)
        ) as cursor:
            return await cursor.fetchone()
    
    async def get_ticket_by_channel(self, channel_id):
        async with self.conn.execute(
            'SELECT * FROM tickets WHERE channel_id = ?', (channel_id,)
        ) as cursor:
            return await cursor.fetchone()
    
    async def get_user_tickets(self, user_id, status='open'):
        async with self.conn.execute(
            'SELECT * FROM tickets WHERE user_id = ? AND status = ? ORDER BY created_at DESC',
            (user_id, status)
        ) as cursor:
            return await cursor.fetchall()
    
    async def get_all_tickets(self, status=None):
        if status:
            query = 'SELECT * FROM tickets WHERE status = ? ORDER BY created_at DESC'
            params = (status,)
        else:
            query = 'SELECT * FROM tickets ORDER BY created_at DESC'
            params = ()
        
        async with self.conn.execute(query, params) as cursor:
            return await cursor.fetchall()
    
    async def claim_ticket(self, ticket_id, admin_id):
        await self.conn.execute(
            'UPDATE tickets SET status = ?, claimed_by = ?, updated_at = CURRENT_TIMESTAMP WHERE ticket_id = ?',
            ('claimed', admin_id, ticket_id)
        )
        await self.conn.commit()
        return True
    
    async def close_ticket(self, ticket_id):
        await self.conn.execute(
            'UPDATE tickets SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE ticket_id = ?',
            ('closed', ticket_id)
        )
        await self.conn.commit()
        return True
    
    async def update_ticket_product(self, ticket_id, product_id):
        await self.conn.execute(
            'UPDATE tickets SET product_id = ?, updated_at = CURRENT_TIMESTAMP WHERE ticket_id = ?',
            (product_id, ticket_id)
        )
        await self.conn.commit()
        return True
    
    async def get_open_ticket_count(self):
        async with self.conn.execute(
            "SELECT COUNT(*) FROM tickets WHERE status IN ('open', 'claimed')"
        ) as cursor:
            result = await cursor.fetchone()
            return result[0] if result else 0
    
    # Settings
    async def set_setting(self, guild_id, key, value):
        await self.conn.execute(
            'INSERT OR REPLACE INTO settings (guild_id, key, value) VALUES (?, ?, ?)',
            (guild_id, key, str(value))
        )
        await self.conn.commit()
        return True
    
    async def get_setting(self, guild_id, key, default=None):
        async with self.conn.execute(
            'SELECT value FROM settings WHERE guild_id = ? AND key = ?',
            (guild_id, key)
        ) as cursor:
            result = await cursor.fetchone()
            return result[0] if result else default
    
    async def get_all_settings(self, guild_id):
        async with self.conn.execute(
            'SELECT key, value FROM settings WHERE guild_id = ?',
            (guild_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return {row[0]: row[1] for row in rows}
    
    async def delete_setting(self, guild_id, key):
        await self.conn.execute(
            'DELETE FROM settings WHERE guild_id = ? AND key = ?',
            (guild_id, key)
        )
        await self.conn.commit()
        return True

# Global database instance
db = Database()
