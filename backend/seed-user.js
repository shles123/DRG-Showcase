const { PrismaClient } = require('./src/generated/prisma/client.js');
const bcrypt = require('bcrypt');

const prisma = new PrismaClient();

async function main() {
    const hashedPassword = await bcrypt.hash('testpassword123', 10);

    const user = await prisma.users.upsert({
        where: { email: 'admin@drg.local' },
        update: {},
        create: {
            email: 'admin@drg.local',
            password: hashedPassword,
            role: 'admin',
        },
    });

    console.log('Created test user:', user);
}

main()
    .catch(console.error)
    .finally(() => prisma.$disconnect());
