#!/usr/bin/env python3
"""
Test parallel vs sequential message sending with Twilio
"""
import os
import asyncio
import time
from dotenv import load_dotenv
from typing import List, Dict, Any
from twilio.rest import Client
from twilio.base.exceptions import TwilioException
import aiohttp

load_dotenv()

class TwilioSender:
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.from_number = f"whatsapp:{os.getenv('TWILIO_WHATSAPP_NUMBER', '+14155238886')}"
        self.to_number = "whatsapp:+918810757656"  # Update with your test number
        
        # Sync client for comparison
        self.sync_client = Client(self.account_sid, self.auth_token)
        
        # Test images from E2E storage
        self.test_images = [
            {
                "url": "https://objectstore.e2enetworks.net/cloths-data/clothes/TSH001.jpg",
                "caption": "Classic T-Shirt - ₹599"
            },
            {
                "url": "https://objectstore.e2enetworks.net/cloths-data/clothes/SHT002.png", 
                "caption": "Formal Shirt - ₹999"
            },
            {
                "url": "https://objectstore.e2enetworks.net/cloths-data/clothes/DRS003.jpg",
                "caption": "Summer Dress - ₹1,299"
            }
        ]
    
    async def send_single_message_async(self, text: str = None, image_url: str = None) -> Dict[str, Any]:
        """Send a single message asynchronously using aiohttp"""
        start_time = time.time()
        
        url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}/Messages.json"
        
        # Build form data
        data = {
            'From': self.from_number,
            'To': self.to_number
        }
        
        if image_url:
            data['MediaUrl'] = image_url
            if text:
                data['Body'] = text
        else:
            data['Body'] = text or "Test message"
        
        # Create basic auth
        auth = aiohttp.BasicAuth(self.account_sid, self.auth_token)
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, data=data, auth=auth) as response:
                    elapsed = time.time() - start_time
                    response_data = await response.json()
                    
                    return {
                        "success": response.status == 201,
                        "time_seconds": elapsed,
                        "status_code": response.status,
                        "sid": response_data.get('sid'),
                        "type": "media" if image_url else "text"
                    }
                    
            except Exception as e:
                elapsed = time.time() - start_time
                return {
                    "success": False,
                    "time_seconds": elapsed,
                    "error": str(e),
                    "type": "media" if image_url else "text"
                }
    
    def send_single_message_sync(self, text: str = None, image_url: str = None) -> Dict[str, Any]:
        """Send a single message synchronously (for sequential test)"""
        start_time = time.time()
        
        try:
            kwargs = {
                'from_': self.from_number,
                'to': self.to_number
            }
            
            if image_url:
                kwargs['media_url'] = [image_url]
                if text:
                    kwargs['body'] = text
            else:
                kwargs['body'] = text or "Test message"
            
            message = self.sync_client.messages.create(**kwargs)
            
            elapsed = time.time() - start_time
            
            return {
                "success": True,
                "time_seconds": elapsed,
                "sid": message.sid,
                "type": "media" if image_url else "text"
            }
            
        except TwilioException as e:
            elapsed = time.time() - start_time
            return {
                "success": False,
                "time_seconds": elapsed,
                "error": str(e),
                "type": "media" if image_url else "text"
            }
    
    async def test_sequential_sending(self) -> Dict[str, Any]:
        """Send messages sequentially (current approach)"""
        print("\n📤 Testing SEQUENTIAL sending with Twilio...")
        start_time = time.time()
        results = []
        
        # Send intro text
        result = self.send_single_message_sync("Here are some clothes for you:")
        results.append(result)
        print(f"  Text message: {result['time_seconds']:.2f}s - {'✅' if result['success'] else '❌'}")
        
        # Send images one by one
        for i, img in enumerate(self.test_images):
            result = self.send_single_message_sync(
                text=img["caption"],
                image_url=img["url"]
            )
            results.append(result)
            print(f"  Image {i+1}: {result['time_seconds']:.2f}s - {'✅' if result['success'] else '❌'}")
            
            # Small delay to avoid rate limits
            if i < len(self.test_images) - 1:
                time.sleep(0.5)
        
        total_time = time.time() - start_time
        successful = sum(1 for r in results if r['success'])
        
        return {
            "method": "sequential",
            "total_time_seconds": total_time,
            "messages_sent": len(results),
            "successful": successful,
            "individual_times": [r['time_seconds'] for r in results],
            "results": results
        }
    
    async def test_parallel_sending(self) -> Dict[str, Any]:
        """Send messages in parallel"""
        print("\n📤 Testing PARALLEL sending with Twilio...")
        start_time = time.time()
        
        # Create all message tasks
        tasks = []
        
        # Text message task
        tasks.append(self.send_single_message_async("Here are some clothes for you:"))
        
        # Image message tasks
        for img in self.test_images:
            tasks.append(self.send_single_message_async(
                text=img["caption"],
                image_url=img["url"]
            ))
        
        # Execute all tasks in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "success": False,
                    "error": str(result),
                    "type": "text" if i == 0 else "media"
                })
            else:
                processed_results.append(result)
        
        total_time = time.time() - start_time
        successful = sum(1 for r in processed_results if r.get('success', False))
        
        # Print individual results
        print(f"  Text message: {processed_results[0].get('time_seconds', 0):.2f}s - {'✅' if processed_results[0].get('success') else '❌'}")
        for i in range(1, len(processed_results)):
            print(f"  Image {i}: {processed_results[i].get('time_seconds', 0):.2f}s - {'✅' if processed_results[i].get('success') else '❌'}")
        
        return {
            "method": "parallel",
            "total_time_seconds": total_time,
            "messages_sent": len(processed_results),
            "successful": successful,
            "individual_times": [r.get('time_seconds', 0) for r in processed_results],
            "results": processed_results
        }
    
    async def test_hybrid_approach(self) -> Dict[str, Any]:
        """Test hybrid: text first, then images in parallel"""
        print("\n📤 Testing HYBRID approach (text first, then parallel images)...")
        start_time = time.time()
        results = []
        
        # Send text first using async
        text_result = await self.send_single_message_async("Here are some clothes for you:")
        results.append(text_result)
        print(f"  Text message: {text_result['time_seconds']:.2f}s - {'✅' if text_result['success'] else '❌'}")
        
        # Small delay to ensure text arrives first
        await asyncio.sleep(0.5)
        
        # Send all images in parallel
        image_tasks = []
        for img in self.test_images:
            image_tasks.append(self.send_single_message_async(
                text=img["caption"],
                image_url=img["url"]
            ))
        
        image_results = await asyncio.gather(*image_tasks, return_exceptions=True)
        
        # Process image results
        for i, result in enumerate(image_results):
            if isinstance(result, Exception):
                results.append({
                    "success": False,
                    "error": str(result),
                    "type": "media"
                })
            else:
                results.append(result)
                print(f"  Image {i+1}: {result.get('time_seconds', 0):.2f}s - {'✅' if result.get('success') else '❌'}")
        
        total_time = time.time() - start_time
        successful = sum(1 for r in results if r.get('success', False))
        
        return {
            "method": "hybrid",
            "total_time_seconds": total_time,
            "messages_sent": len(results),
            "successful": successful,
            "individual_times": [r.get('time_seconds', 0) for r in results],
            "results": results
        }
    
    async def test_batched_approach(self) -> Dict[str, Any]:
        """Test sending with rate limit awareness"""
        print("\n📤 Testing BATCHED approach (respecting rate limits)...")
        start_time = time.time()
        results = []
        
        # Send text first
        text_result = await self.send_single_message_async("Here are some clothes for you:")
        results.append(text_result)
        print(f"  Text message: {text_result['time_seconds']:.2f}s - {'✅' if text_result['success'] else '❌'}")
        
        # Send images in small batches (2 at a time)
        batch_size = 2
        for i in range(0, len(self.test_images), batch_size):
            batch = self.test_images[i:i+batch_size]
            batch_tasks = []
            
            for img in batch:
                batch_tasks.append(self.send_single_message_async(
                    text=img["caption"],
                    image_url=img["url"]
                ))
            
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            for j, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    results.append({
                        "success": False,
                        "error": str(result),
                        "type": "media"
                    })
                else:
                    results.append(result)
                    print(f"  Image {i+j+1}: {result.get('time_seconds', 0):.2f}s - {'✅' if result.get('success') else '❌'}")
            
            # Delay between batches
            if i + batch_size < len(self.test_images):
                await asyncio.sleep(0.5)
        
        total_time = time.time() - start_time
        successful = sum(1 for r in results if r.get('success', False))
        
        return {
            "method": "batched",
            "total_time_seconds": total_time,
            "messages_sent": len(results),
            "successful": successful,
            "individual_times": [r.get('time_seconds', 0) for r in results],
            "results": results
        }


async def main():
    """Run all tests and compare results"""
    print("🧪 Twilio Parallel Sending Test\n")
    print("⚠️  Note: Make sure to update the 'to_number' with your WhatsApp number!\n")
    
    sender = TwilioSender()
    
    # Check if credentials are set
    if not sender.account_sid or not sender.auth_token:
        print("❌ Missing Twilio credentials. Please set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN")
        return
    
    # Test sequential sending
    sequential_result = await sender.test_sequential_sending()
    await asyncio.sleep(3)  # Wait between tests
    
    # Test parallel sending
    parallel_result = await sender.test_parallel_sending()
    await asyncio.sleep(3)  # Wait between tests
    
    # Test hybrid approach
    hybrid_result = await sender.test_hybrid_approach()
    await asyncio.sleep(3)  # Wait between tests
    
    # Test batched approach
    batched_result = await sender.test_batched_approach()
    
    # Compare results
    print("\n" + "="*60)
    print("📊 RESULTS COMPARISON\n")
    
    all_results = [sequential_result, parallel_result, hybrid_result, batched_result]
    for result in all_results:
        method = result['method'].upper()
        print(f"{method} METHOD:")
        print(f"  Total time: {result['total_time_seconds']:.2f}s")
        print(f"  Messages sent: {result['messages_sent']}")
        print(f"  Successful: {result['successful']}")
        print(f"  Average time per message: {result['total_time_seconds']/result['messages_sent']:.2f}s")
        print(f"  Individual times: {[f'{t:.2f}s' for t in result['individual_times']]}")
        print()
    
    # Calculate improvements
    seq_time = sequential_result['total_time_seconds']
    par_time = parallel_result['total_time_seconds']
    hyb_time = hybrid_result['total_time_seconds']
    bat_time = batched_result['total_time_seconds']
    
    print("🚀 PERFORMANCE IMPROVEMENTS:")
    print(f"  Parallel vs Sequential: {((seq_time - par_time) / seq_time * 100):.1f}% faster")
    print(f"  Hybrid vs Sequential: {((seq_time - hyb_time) / seq_time * 100):.1f}% faster")
    print(f"  Batched vs Sequential: {((seq_time - bat_time) / seq_time * 100):.1f}% faster")
    
    # Find the fastest method
    times = [(seq_time, "Sequential"), (par_time, "Parallel"), (hyb_time, "Hybrid"), (bat_time, "Batched")]
    fastest = min(times)[1]
    
    print(f"\n💡 RECOMMENDATIONS:")
    print(f"  Fastest method: {fastest}")
    
    # Analyze failure rates
    total_sent = sum(r['messages_sent'] for r in all_results)
    total_successful = sum(r['successful'] for r in all_results)
    failure_rate = (total_sent - total_successful) / total_sent * 100 if total_sent > 0 else 0
    
    if failure_rate > 10:
        print(f"  ⚠️  High failure rate ({failure_rate:.1f}%) - consider batched approach")
    
    print("\n📝 NOTES:")
    print("  - Twilio has rate limits (1 msg/sec for WhatsApp)")
    print("  - Parallel sending may hit rate limits")
    print("  - Batched approach balances speed and reliability")
    print("  - Consider implementing exponential backoff for retries")


if __name__ == "__main__":
    asyncio.run(main())