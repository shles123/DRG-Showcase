import prisma from '../../shared/db';
import bcrypt from 'bcrypt';
import jwt from 'jsonwebtoken';
import { LoginInput } from './login.schema';

export class LoginService {
    async login(data: LoginInput) {
        const { email, password } = data;

        // 1. Find user
        const user = await prisma.users.findUnique({
            where: { email },
        });

        if (!user) {
            throw new Error('Invalid credentials');
        }

        // 2. Verify password
        const isPasswordValid = await bcrypt.compare(password, user.password);

        if (!isPasswordValid) {
            throw new Error('Invalid credentials');
        }

        // 3. Generate Token
        const token = jwt.sign(
            { userId: user.id, role: user.role },
            process.env.JWT_SECRET || 'default_dev_secret',
            { expiresIn: '1d' }
        );

        return {
            token,
            user: {
                id: user.id,
                email: user.email,
                role: user.role,
            },
        };
    }
}

export const loginService = new LoginService();
