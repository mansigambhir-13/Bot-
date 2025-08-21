"""
Patch for mem0ai library to fix uninitialized variable error
"""

import os
import logging

logger = logging.getLogger(__name__)

def patch_mem0_async_add():
    """Patch the mem0 library to fix the uninitialized variable error"""
    try:
        import site
        site_packages = site.getsitepackages()[0]
        mem0_file_path = os.path.join(site_packages, "mem0", "memory", "main.py")
        
        # Check if file exists
        if not os.path.exists(mem0_file_path):
            logger.warning(f"mem0 main.py not found at {mem0_file_path}")
            return False
            
        # Read the file
        with open(mem0_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if already patched
        if "new_memories_with_actions = {}" in content and content.count("new_memories_with_actions = {}") > 2:
            logger.info("mem0 already patched")
            return True
            
        # Find the line before "if new_retrieved_facts:" in async method
        lines = content.split('\n')
        patched = False
        
        for i, line in enumerate(lines):
            # Look for the async version around line 1203
            if i > 1190 and i < 1210 and line.strip() == "if new_retrieved_facts:":
                # Check if previous lines don't already have the initialization
                if i > 0 and "new_memories_with_actions = {}" not in lines[i-1]:
                    # Insert initialization before the if statement
                    lines.insert(i, "        new_memories_with_actions = {}")
                    patched = True
                    logger.info(f"Patched mem0 at line {i}")
                    break
        
        if patched:
            # Write the patched content back
            with open(mem0_file_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            logger.info("Successfully patched mem0 library")
            return True
        else:
            logger.warning("Could not find the line to patch")
            return False
            
    except Exception as e:
        logger.error(f"Error patching mem0: {e}")
        return False

# Apply the patch when this module is imported
if __name__ == "__main__":
    patch_mem0_async_add()