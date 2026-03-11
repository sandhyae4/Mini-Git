import os
import json
import hashlib
import shutil
from datetime import datetime

import utils.transport
import utils.session
class MiniGit:
    def __init__(self, repo_path='.'):
        self.repo_path = repo_path
        self.git_dir = os.path.join(repo_path, '.minigit')
        self.objects_dir = os.path.join(self.git_dir, 'objects')
        self.refs_dir = os.path.join(self.git_dir, 'refs')
        self.staging_file = os.path.join(self.git_dir, 'staging.json')
        self.head_file = os.path.join(self.git_dir, 'HEAD')
        self.commits_file = os.path.join(self.git_dir, 'commits.json')
        
    def init(self):
        """Initialize repository"""
        if os.path.exists(self.git_dir):
            return "Repository already initialized"
        
        os.makedirs(self.objects_dir, exist_ok=True)
        os.makedirs(self.refs_dir, exist_ok=True)
        
        with open(self.staging_file, 'w') as f:
            json.dump([], f)
        
        with open(self.head_file, 'w') as f:
            f.write('master')
        
        with open(self.commits_file, 'w') as f:
            json.dump({'master': []}, f)
        
        return "Initialized empty MiniGit repository"
    
    def _hash_content(self, content):
        """Generate hash for content"""
        return hashlib.sha256(content.encode()).hexdigest()[:10]
    
    def add(self, filename):
        """Add file to staging area"""
        if not os.path.exists(self.git_dir):
            return "Not a git repository. Run 'init' first"
        
        filepath = os.path.join(self.repo_path, filename)
        if not os.path.exists(filepath):
            return f"Error: File '{filename}' not found"
        
        with open(filepath, 'r') as f:
            content = f.read()
        
        file_hash = self._hash_content(content)
        
        # Store in objects
        obj_path = os.path.join(self.objects_dir, file_hash)
        with open(obj_path, 'w') as f:
            f.write(content)
        
        # Add to staging
        with open(self.staging_file, 'r') as f:
            staging = json.load(f)
        
        staging = [s for s in staging if s['filename'] != filename]
        staging.append({'filename': filename, 'hash': file_hash})
        
        with open(self.staging_file, 'w') as f:
            json.dump(staging, f)
        
        return f"Added '{filename}' to staging area"
    
    def commit(self, message):
        """Commit staged changes"""
        if not os.path.exists(self.git_dir):
            return "Not a git repository"
        
        with open(self.staging_file, 'r') as f:
            staging = json.load(f)
        
        if not staging:
            return "Nothing to commit"
        
        with open(self.head_file, 'r') as f:
            current_branch = f.read().strip()
        
        with open(self.commits_file, 'r') as f:
            commits = json.load(f)
        
        if current_branch not in commits:
            commits[current_branch] = []
        
        parent = commits[current_branch][-1]['id'] if commits[current_branch] else None
        
        commit_data = {
            'id': self._hash_content(message + str(datetime.now())),
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'files': staging,
            'parent': parent,
            'branch': current_branch
        }
        
        commits[current_branch].append(commit_data)
        
        with open(self.commits_file, 'w') as f:
            json.dump(commits, f, indent=2)
        
        # Clear staging
        with open(self.staging_file, 'w') as f:
            json.dump([], f)
        
        return f"[{current_branch} {commit_data['id']}] {message}"
    
    def log(self):
        """Show commit history"""
        if not os.path.exists(self.git_dir):
            return "Not a git repository"
        
        with open(self.head_file, 'r') as f:
            current_branch = f.read().strip()
        
        with open(self.commits_file, 'r') as f:
            commits = json.load(f)
        
        if current_branch not in commits or not commits[current_branch]:
            return "No commits yet"
        
        result = []
        for commit in reversed(commits[current_branch]):
            result.append(f"commit {commit['id']}")
            result.append(f"Date: {commit['timestamp']}")
            result.append(f"    {commit['message']}")
            result.append("")
        
        return '\n'.join(result)
    
    def checkout(self, commit_id):
        """Checkout specific commit"""
        if not os.path.exists(self.git_dir):
            return "Not a git repository"
        
        with open(self.commits_file, 'r') as f:
            commits = json.load(f)
        
        target_commit = None
        for branch, branch_commits in commits.items():
            for commit in branch_commits:
                if commit['id'].startswith(commit_id):
                    target_commit = commit
                    break
            if target_commit:
                break
        
        if not target_commit:
            return f"Commit '{commit_id}' not found"
        
        # Restore files
        for file_info in target_commit['files']:
            obj_path = os.path.join(self.objects_dir, file_info['hash'])
            with open(obj_path, 'r') as f:
                content = f.read()
            
            file_path = os.path.join(self.repo_path, file_info['filename'])
            with open(file_path, 'w') as f:
                f.write(content)
        
        return f"Checked out commit {target_commit['id']}"
    
    def branch(self, branch_name=None):
        """Create or list branches"""
        if not os.path.exists(self.git_dir):
            return "Not a git repository"
        
        with open(self.commits_file, 'r') as f:
            commits = json.load(f)
        
        with open(self.head_file, 'r') as f:
            current_branch = f.read().strip()
        
        if branch_name:
            if branch_name in commits:
                return f"Branch '{branch_name}' already exists"
            commits[branch_name] = commits[current_branch].copy()
            with open(self.commits_file, 'w') as f:
                json.dump(commits, f, indent=2)
            return f"Created branch '{branch_name}'"
        else:
            result = []
            for branch in commits.keys():
                prefix = "* " if branch == current_branch else "  "
                result.append(f"{prefix}{branch}")
            return '\n'.join(result)
    
    def switch(self, branch_name):
        """Switch to different branch"""
        if not os.path.exists(self.git_dir):
            return "Not a git repository"
        
        with open(self.commits_file, 'r') as f:
            commits = json.load(f)
        
        if branch_name not in commits:
            return f"Branch '{branch_name}' not found"
        
        with open(self.head_file, 'w') as f:
            f.write(branch_name)
        
        # Restore files from latest commit
        if commits[branch_name]:
            latest = commits[branch_name][-1]
            for file_info in latest['files']:
                obj_path = os.path.join(self.objects_dir, file_info['hash'])
                with open(obj_path, 'r') as f:
                    content = f.read()
                file_path = os.path.join(self.repo_path, file_info['filename'])
                with open(file_path, 'w') as f:
                    f.write(content)
        
        return f"Switched to branch '{branch_name}'"
    
    def status(self):
        """Show repository status"""
        if not os.path.exists(self.git_dir):
            return "Not a git repository"
        
        with open(self.head_file, 'r') as f:
            current_branch = f.read().strip()
        
        with open(self.staging_file, 'r') as f:
            staging = json.load(f)
        
        result = [f"On branch {current_branch}", ""]
        
        if staging:
            result.append("Changes to be committed:")
            for item in staging:
                result.append(f"  modified: {item['filename']}")
        else:
            result.append("Nothing staged for commit")
        
        return '\n'.join(result)

def main():
    print("=== Mini Git (Version Control System) ===\n")
    
    git = MiniGit()
    
    print("Commands:")
    print("  init                - Initialize repository")
    print("  add <file>          - Add file to staging")
    print("  commit <message>    - Commit staged changes")
    print("  log                 - Show commit history")
    print("  checkout <id>       - Checkout specific commit")
    print("  branch [name]       - Create or list branches")
    print("  switch <branch>     - Switch to branch")
    print("  status              - Show repository status")
    print("  exit                - Quit\n")
    
    while True:
        try:
            cmd = input("git> ").strip().split(maxsplit=1)
            
            if not cmd:
                continue
            
            if cmd[0] == 'exit':
                break
            
            elif cmd[0] == 'init':
                print(git.init())
            
            elif cmd[0] == 'add' and len(cmd) > 1:
                print(git.add(cmd[1]))
            
            elif cmd[0] == 'commit' and len(cmd) > 1:
                print(git.commit(cmd[1]))
            
            elif cmd[0] == 'log':
                print(git.log())
            
            elif cmd[0] == 'checkout' and len(cmd) > 1:
                print(git.checkout(cmd[1]))
            
            elif cmd[0] == 'branch':
                if len(cmd) > 1:
                    print(git.branch(cmd[1]))
                else:
                    print(git.branch())
            
            elif cmd[0] == 'switch' and len(cmd) > 1:
                print(git.switch(cmd[1]))
            
            elif cmd[0] == 'status':
                print(git.status())
            
            else:
                print("Invalid command or missing arguments")
            
            print()
            
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break

if __name__ == '__main__':
    main()
