import asyncio
import unittest
from fastapi import HTTPException
from telegram_security import TelegramBodyLimit,LoginBudget,protected_path,MAX_JSON_BYTES

class SecurityTests(unittest.TestCase):
    def test_budget(self):
        clock=[0]
        budget=LoginBudget(limit=2,window=60,clock=lambda:clock[0])
        budget.check();budget.check()
        with self.assertRaises(HTTPException) as e:budget.check()
        self.assertEqual(e.exception.status_code,429)
        clock[0]=60
        budget.check()

    def test_route_boundary(self):
        self.assertTrue(protected_path("/api/auth/telegram/login"))
        self.assertFalse(protected_path("/api/auth/telegram-extra"))
        self.assertFalse(protected_path("/api/books/photo"))

    def test_body_limit(self):
        async def run(path,chunks,headers=()):
            output=[]
            async def app(scope,receive,send):
                msg=await receive()
                output.append(("body",len(msg["body"])))
            async def send(message):
                if message["type"]=="http.response.start":output.append(("status",message["status"]))
            queue=iter([{"type":"http.request","body":chunk,"more_body":i<len(chunks)-1} for i,chunk in enumerate(chunks)])
            async def receive():return next(queue,{"type":"http.disconnect"})
            await TelegramBodyLimit(app)({"type":"http","method":"POST","path":path,"headers":list(headers)},receive,send)
            return output
        self.assertEqual(asyncio.run(run("/api/auth/telegram/login",[b"x"*MAX_JSON_BYTES,b"x"])),[("status",413)])
        self.assertEqual(asyncio.run(run("/api/auth/telegram/login",[b"abc",b"def"])),[("body",6)])
        self.assertEqual(asyncio.run(run("/api/auth/telegram/login",[b"a"],[(b"content-length",b"2")])),[("status",400)])
        self.assertEqual(asyncio.run(run("/api/books/photo",[b"x"*(MAX_JSON_BYTES+1)])),[("body",MAX_JSON_BYTES+1)])
if __name__=="__main__":unittest.main()
