import open from 'open';

// Delay helper
const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

export async function runDemo() {
  console.log('Starting navigation demo...');
  
  const steps = [];
  
  try {
    // Step 1: Open browser with example.com
    console.log('Step 1: Opening browser with example.com...');
    await open('https://example.com');
    
    steps.push({
      step: 1,
      action: 'open_browser',
      url: 'https://example.com',
      timestamp: new Date().toISOString()
    });
    
    // Step 2: Wait 3 seconds for page to load
    console.log('Step 2: Waiting 3 seconds for page to load...');
    await delay(3000);
    
    // Step 3: Type "test" in address bar (simulated with new URL)
    console.log('Step 3: Simulating typing "test" and pressing Enter...');
    // Since we can't directly type in address bar without robotjs,
    // we'll open a search page to simulate the behavior
    await open('https://www.google.com/search?q=test');
    
    steps.push({
      step: 3,
      action: 'type_and_search',
      query: 'test',
      timestamp: new Date().toISOString()
    });
    
    // Step 4: Keep browser in view for 5 seconds
    console.log('Step 4: Browser in view for 5 seconds...');
    await delay(5000);
    
    steps.push({
      step: 4,
      action: 'view_browser',
      duration: '5 seconds',
      timestamp: new Date().toISOString()
    });
    
    // Step 5: Return to localhost app
    console.log('Step 5: Returning to localhost app...');
    await open('http://localhost:5174');
    
    steps.push({
      step: 5,
      action: 'return_to_app',
      url: 'http://localhost:5174',
      timestamp: new Date().toISOString()
    });
    
    return {
      success: true,
      message: 'Navigation demo completed successfully',
      steps: steps,
      totalDuration: '11 seconds',
      note: 'Returned to localhost app'
    };
    
  } catch (error) {
    console.error('Demo error:', error);
    return {
      success: false,
      error: error.message,
      steps: steps
    };
  }
}

// Windows-specific implementation using PowerShell (alternative)
export async function runDemoWindows() {
  console.log('Starting Windows navigation demo...');
  
  try {
    const { exec } = await import('child_process');
    const { promisify } = await import('util');
    const execAsync = promisify(exec);
    
    // Open browser with example.com
    await execAsync('start https://example.com');
    await delay(3000);
    
    // Open search
    await execAsync('start https://www.google.com/search?q=test');
    await delay(5000);
    
    // Return to localhost
    await execAsync('start http://localhost:5174');
    
    return {
      success: true,
      message: 'Windows demo completed - returned to localhost'
    };
  } catch (error) {
    // Fallback to open library
    return runDemo();
  }
}