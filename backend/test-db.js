const { Pool } = require('pg');
require('dotenv').config();

const connectionString = process.env.DATABASE_URL;
console.log('Testing connection to:', connectionString ? connectionString.substring(0, 20) + '...' : 'UNDEFINED');

const pool = new Pool({ connectionString });

pool.query('SELECT NOW()', (err, res) => {
    if (err) {
        console.error('Connection failed:', err);
        console.error(err.stack);
    } else {
        console.log('Connection successful:', res.rows[0]);
    }
    pool.end();
});
