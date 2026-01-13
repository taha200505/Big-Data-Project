#!/usr/bin/env python3
"""
HDFS Utilities for Procurement Pipeline
Wrapper functions for HDFS operations via docker exec
"""

import subprocess
import os
from datetime import datetime

class HDFSClient:
    """Simple HDFS client using docker exec commands"""
    
    def __init__(self, container_name='namenode'):
        self.container_name = container_name
    
    def _exec_hdfs_command(self, command):
        """Execute HDFS command inside namenode container"""
        full_command = f"docker exec {self.container_name} hdfs {command}"
        try:
            result = subprocess.run(
                full_command,
                shell=True,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout
        except subprocess.CalledProcessError as e:
            print(f"ERROR executing HDFS command: {e.stderr}")
            raise
    
    def mkdir(self, path, parents=True):
        """Create HDFS directory"""
        flag = "-p" if parents else ""
        command = f"dfs -mkdir {flag} {path}"
        return self._exec_hdfs_command(command)
    
    def put(self, local_path, hdfs_path, force=True):
        """Upload file to HDFS"""
        flag = "-f" if force else ""
        command = f"dfs -put {flag} {local_path} {hdfs_path}"
        return self._exec_hdfs_command(command)
    
    def ls(self, path):
        """List HDFS directory contents"""
        command = f"dfs -ls {path}"
        try:
            return self._exec_hdfs_command(command)
        except:
            return None
    
    def test_exists(self, path):
        """Test if HDFS path exists"""
        command = f"dfs -test -e {path}"
        try:
            self._exec_hdfs_command(command)
            return True
        except:
            return False
    
    def rm(self, path, recursive=True):
        """Remove HDFS path"""
        flag = "-r" if recursive else ""
        command = f"dfs -rm {flag} {path}"
        return self._exec_hdfs_command(command)
    
    def get_file_size(self, path):
        """Get file size in bytes"""
        command = f"dfs -du -s {path}"
        result = self._exec_hdfs_command(command)
        # Parse output: "bytes bytes path"
        parts = result.strip().split()
        return int(parts[0]) if parts else 0
    
    def copyFromLocal(self, local_path, hdfs_path):
        """Copy from local to HDFS (alternative to put)"""
        return self.put(local_path, hdfs_path)
    
    def setup_directory_structure(self, base_path='/procurement'):
        """Create standard HDFS directory structure for pipeline"""
        directories = [
            f'{base_path}/raw/orders',
            f'{base_path}/raw/stock',
            f'{base_path}/processed/aggregated_orders',
            f'{base_path}/processed/net_demand',
            f'{base_path}/output/supplier_orders',
            f'{base_path}/logs/exceptions'
        ]
        
        print("Creating HDFS directory structure...")
        for directory in directories:
            try:
                self.mkdir(directory, parents=True)
                print(f"  ✓ Created: {directory}")
            except Exception as e:
                print(f"  ✗ Failed: {directory} ({e})")
        
        print("✓ HDFS directory structure created")

def copy_to_namenode_container(local_file, container_path='/data'):
    """
    Copy file to namenode container filesystem first
    This is needed because 'hdfs dfs -put' requires the file to be accessible
    from within the container
    """
    container_dest = f'{container_path}/{os.path.basename(local_file)}'
    command = f"docker cp {local_file} namenode:{container_dest}"
    
    try:
        subprocess.run(command, shell=True, check=True, capture_output=True)
        return container_dest
    except subprocess.CalledProcessError as e:
        print(f"ERROR copying to container: {e}")
        raise

if __name__ == "__main__":
    # Test HDFS connection and setup
    print("=" * 60)
    print("HDFS UTILITIES TEST")
    print("=" * 60)
    
    client = HDFSClient()
    
    # Test connection
    try:
        result = client.ls('/')
        print("✓ HDFS connection successful")
        print(f"\nRoot directory contents:\n{result}")
    except Exception as e:
        print(f"✗ HDFS connection failed: {e}")
    
    # Setup directory structure
    print("\n" + "=" * 60)
    client.setup_directory_structure()
    print("=" * 60)