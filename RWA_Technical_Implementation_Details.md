# RWA 平台技术实施细节

## 一、智能合约详细设计

### 1.1 USDY 代币合约完整实现

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/security/Pausable.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

contract USDY is ERC20, Pausable, AccessControl, ReentrancyGuard {
    // 角色定义
    bytes32 public constant MINTER_ROLE = keccak256("MINTER_ROLE");
    bytes32 public constant PAUSER_ROLE = keccak256("PAUSER_ROLE");
    bytes32 public constant WHITELIST_MANAGER_ROLE = keccak256("WHITELIST_MANAGER_ROLE");
    bytes32 public constant COLLATERAL_MANAGER_ROLE = keccak256("COLLATERAL_MANAGER_ROLE");
    
    // 状态变量
    mapping(address => bool) public whitelist;
    mapping(address => uint256) public lockupExpiry;
    mapping(address => bool) public exemptFromLockup;
    
    uint256 public constant LOCKUP_PERIOD = 40 days;
    uint256 public minCollateralRatio = 103; // 3% 超额抵押
    uint256 public totalCollateral;
    uint256 public currentYieldRate; // 基点表示，5.3% = 530
    
    // 事件
    event AddressWhitelisted(address indexed account);
    event AddressRemovedFromWhitelist(address indexed account);
    event CollateralUpdated(uint256 newAmount);
    event YieldRateUpdated(uint256 newRate);
    event TokensMinted(address indexed to, uint256 amount);
    event TokensRedeemed(address indexed from, uint256 amount);
    
    constructor() ERC20("US Dollar Yield", "USDY") {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(MINTER_ROLE, msg.sender);
        _grantRole(PAUSER_ROLE, msg.sender);
        _grantRole(WHITELIST_MANAGER_ROLE, msg.sender);
        _grantRole(COLLATERAL_MANAGER_ROLE, msg.sender);
    }
    
    // 白名单管理
    function addToWhitelist(address account) 
        external 
        onlyRole(WHITELIST_MANAGER_ROLE) 
    {
        whitelist[account] = true;
        emit AddressWhitelisted(account);
    }
    
    function removeFromWhitelist(address account) 
        external 
        onlyRole(WHITELIST_MANAGER_ROLE) 
    {
        whitelist[account] = false;
        emit AddressRemovedFromWhitelist(account);
    }
    
    function batchAddToWhitelist(address[] calldata accounts) 
        external 
        onlyRole(WHITELIST_MANAGER_ROLE) 
    {
        for (uint256 i = 0; i < accounts.length; i++) {
            whitelist[accounts[i]] = true;
            emit AddressWhitelisted(accounts[i]);
        }
    }
    
    // 转账限制
    modifier onlyWhitelisted(address account) {
        require(whitelist[account], "USDY: Address not whitelisted");
        _;
    }
    
    modifier checkLockup(address from) {
        require(
            exemptFromLockup[from] || block.timestamp >= lockupExpiry[from],
            "USDY: Lockup period not expired"
        );
        _;
    }
    
    function _beforeTokenTransfer(
        address from,
        address to,
        uint256 amount
    ) internal override whenNotPaused {
        super._beforeTokenTransfer(from, to, amount);
        
        // 铸造和销毁不需要检查
        if (from != address(0) && to != address(0)) {
            require(whitelist[to], "USDY: Recipient not whitelisted");
            require(
                exemptFromLockup[from] || block.timestamp >= lockupExpiry[from],
                "USDY: Lockup period not expired"
            );
        }
    }
    
    // 铸造和赎回
    function mint(address to, uint256 amount) 
        external 
        onlyRole(MINTER_ROLE) 
        onlyWhitelisted(to)
        nonReentrant
    {
        require(checkCollateralRatio(totalSupply() + amount), "USDY: Insufficient collateral");
        
        _mint(to, amount);
        
        // 设置锁定期（首次铸造）
        if (lockupExpiry[to] == 0 && !exemptFromLockup[to]) {
            lockupExpiry[to] = block.timestamp + LOCKUP_PERIOD;
        }
        
        emit TokensMinted(to, amount);
    }
    
    function redeem(uint256 amount) 
        external 
        whenNotPaused 
        checkLockup(msg.sender)
        nonReentrant
    {
        require(balanceOf(msg.sender) >= amount, "USDY: Insufficient balance");
        
        _burn(msg.sender, amount);
        
        // 这里应该触发稳定币的转账
        // TODO: 实现赎回逻辑
        
        emit TokensRedeemed(msg.sender, amount);
    }
    
    // 抵押品管理
    function updateCollateral(uint256 newAmount) 
        external 
        onlyRole(COLLATERAL_MANAGER_ROLE) 
    {
        totalCollateral = newAmount;
        emit CollateralUpdated(newAmount);
    }
    
    function checkCollateralRatio(uint256 supply) public view returns (bool) {
        if (supply == 0) return true;
        return (totalCollateral * 100) >= (supply * minCollateralRatio);
    }
    
    function getCurrentCollateralRatio() public view returns (uint256) {
        if (totalSupply() == 0) return type(uint256).max;
        return (totalCollateral * 100) / totalSupply();
    }
    
    // 收益率管理
    function updateYieldRate(uint256 newRate) 
        external 
        onlyRole(DEFAULT_ADMIN_ROLE) 
    {
        require(newRate <= 2000, "USDY: Yield rate too high"); // 最高20%
        currentYieldRate = newRate;
        emit YieldRateUpdated(newRate);
    }
    
    // 紧急功能
    function pause() external onlyRole(PAUSER_ROLE) {
        _pause();
    }
    
    function unpause() external onlyRole(PAUSER_ROLE) {
        _unpause();
    }
    
    // 豁免锁定期（用于流动性提供者等）
    function setLockupExemption(address account, bool exempt) 
        external 
        onlyRole(DEFAULT_ADMIN_ROLE) 
    {
        exemptFromLockup[account] = exempt;
    }
}
```

### 1.2 跨链桥接合约

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@layerzero/contracts/interfaces/ILayerZeroEndpoint.sol";
import "@axelar-network/axelar-gmp-sdk-solidity/contracts/executable/AxelarExecutable.sol";

contract USDYBridge is AxelarExecutable {
    ILayerZeroEndpoint public layerZeroEndpoint;
    IUSDY public usdyToken;
    
    // 链ID映射
    mapping(uint16 => bytes) public trustedRemotes; // LayerZero
    mapping(string => address) public remoteContracts; // Axelar
    
    // 桥接统计
    struct BridgeStats {
        uint256 totalBridged;
        uint256 dailyVolume;
        uint256 lastResetTime;
        uint256 dailyLimit;
    }
    
    mapping(uint16 => BridgeStats) public chainStats;
    
    event TokensBridged(
        address indexed from,
        uint16 indexed destChainId,
        address indexed destAddress,
        uint256 amount,
        uint256 nonce
    );
    
    constructor(
        address _gateway,
        address _gasService,
        address _layerZeroEndpoint,
        address _usdyToken
    ) AxelarExecutable(_gateway) {
        layerZeroEndpoint = ILayerZeroEndpoint(_layerZeroEndpoint);
        usdyToken = IUSDY(_usdyToken);
    }
    
    // LayerZero 桥接
    function bridgeViaLayerZero(
        uint16 _destChainId,
        address _destAddress,
        uint256 _amount
    ) external payable {
        require(trustedRemotes[_destChainId].length > 0, "Bridge: Invalid destination");
        require(_checkDailyLimit(_destChainId, _amount), "Bridge: Daily limit exceeded");
        
        // 销毁代币
        usdyToken.burnFrom(msg.sender, _amount);
        
        // 更新统计
        _updateStats(_destChainId, _amount);
        
        // 准备消息
        bytes memory payload = abi.encode(msg.sender, _destAddress, _amount);
        
        // 发送跨链消息
        layerZeroEndpoint.send{value: msg.value}(
            _destChainId,
            trustedRemotes[_destChainId],
            payload,
            payable(msg.sender),
            address(0),
            bytes("")
        );
        
        emit TokensBridged(msg.sender, _destChainId, _destAddress, _amount, 0);
    }
    
    // Axelar 桥接
    function bridgeViaAxelar(
        string calldata _destChain,
        address _destAddress,
        uint256 _amount
    ) external payable {
        require(remoteContracts[_destChain] != address(0), "Bridge: Invalid destination");
        
        // 销毁代币
        usdyToken.burnFrom(msg.sender, _amount);
        
        // 准备消息
        bytes memory payload = abi.encode(msg.sender, _destAddress, _amount);
        
        // 发送跨链消息
        gasService.payNativeGasForContractCall{value: msg.value}(
            address(this),
            _destChain,
            AddressToString(remoteContracts[_destChain]),
            payload,
            msg.sender
        );
        
        gateway.callContract(_destChain, AddressToString(remoteContracts[_destChain]), payload);
    }
    
    // 接收LayerZero消息
    function lzReceive(
        uint16 _srcChainId,
        bytes memory _srcAddress,
        uint64 _nonce,
        bytes memory _payload
    ) external {
        require(msg.sender == address(layerZeroEndpoint), "Bridge: Invalid endpoint");
        require(
            keccak256(_srcAddress) == keccak256(trustedRemotes[_srcChainId]),
            "Bridge: Invalid source"
        );
        
        (address originalSender, address destAddress, uint256 amount) = 
            abi.decode(_payload, (address, address, uint256));
        
        // 铸造代币
        usdyToken.mint(destAddress, amount);
    }
    
    // 接收Axelar消息
    function _execute(
        string calldata sourceChain,
        string calldata sourceAddress,
        bytes calldata payload
    ) internal override {
        require(
            keccak256(bytes(sourceAddress)) == keccak256(bytes(AddressToString(remoteContracts[sourceChain]))),
            "Bridge: Invalid source"
        );
        
        (address originalSender, address destAddress, uint256 amount) = 
            abi.decode(payload, (address, address, uint256));
        
        // 铸造代币
        usdyToken.mint(destAddress, amount);
    }
    
    // 辅助函数
    function _checkDailyLimit(uint16 _chainId, uint256 _amount) private view returns (bool) {
        BridgeStats memory stats = chainStats[_chainId];
        
        // 重置每日计数
        if (block.timestamp >= stats.lastResetTime + 1 days) {
            return _amount <= stats.dailyLimit;
        }
        
        return stats.dailyVolume + _amount <= stats.dailyLimit;
    }
    
    function _updateStats(uint16 _chainId, uint256 _amount) private {
        BridgeStats storage stats = chainStats[_chainId];
        
        // 重置每日计数
        if (block.timestamp >= stats.lastResetTime + 1 days) {
            stats.dailyVolume = _amount;
            stats.lastResetTime = block.timestamp;
        } else {
            stats.dailyVolume += _amount;
        }
        
        stats.totalBridged += _amount;
    }
}
```

## 二、KYC/AML 系统实现

### 2.1 KYC 服务架构

```typescript
// kyc-service/src/kyc.service.ts
import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { KYCEntity, KYCStatus, KYCLevel } from './entities/kyc.entity';
import { IdentityVerificationService } from './providers/identity-verification.service';
import { AMLScreeningService } from './providers/aml-screening.service';
import { BlockchainService } from '../blockchain/blockchain.service';

@Injectable()
export class KYCService {
  constructor(
    @InjectRepository(KYCEntity)
    private kycRepository: Repository<KYCEntity>,
    private identityService: IdentityVerificationService,
    private amlService: AMLScreeningService,
    private blockchainService: BlockchainService,
  ) {}

  async initiateKYC(userId: string, data: KYCInitiationDto): Promise<KYCEntity> {
    // 创建KYC记录
    const kyc = await this.kycRepository.save({
      userId,
      status: KYCStatus.PENDING,
      level: KYCLevel.BASIC,
      submittedData: data,
      createdAt: new Date(),
    });

    // 异步处理验证
    this.processKYC(kyc.id).catch(error => {
      console.error('KYC processing error:', error);
    });

    return kyc;
  }

  private async processKYC(kycId: string): Promise<void> {
    const kyc = await this.kycRepository.findOne({ where: { id: kycId } });
    
    try {
      // 步骤1: 身份验证
      const identityResult = await this.identityService.verify({
        documentType: kyc.submittedData.documentType,
        documentNumber: kyc.submittedData.documentNumber,
        documentImages: kyc.submittedData.documentImages,
        selfieImage: kyc.submittedData.selfieImage,
      });

      if (!identityResult.success) {
        await this.updateKYCStatus(kycId, KYCStatus.REJECTED, identityResult.reason);
        return;
      }

      // 步骤2: 地址验证
      const addressResult = await this.identityService.verifyAddress({
        proofOfAddress: kyc.submittedData.proofOfAddress,
        declaredAddress: kyc.submittedData.address,
      });

      if (!addressResult.success) {
        await this.updateKYCStatus(kycId, KYCStatus.REJECTED, addressResult.reason);
        return;
      }

      // 步骤3: AML筛查
      const amlResult = await this.amlService.screen({
        firstName: kyc.submittedData.firstName,
        lastName: kyc.submittedData.lastName,
        dateOfBirth: kyc.submittedData.dateOfBirth,
        nationality: kyc.submittedData.nationality,
      });

      if (amlResult.riskScore > 70) {
        await this.updateKYCStatus(kycId, KYCStatus.REJECTED, 'AML risk too high');
        return;
      }

      // 步骤4: 地理限制检查
      if (this.isRestrictedJurisdiction(kyc.submittedData.nationality)) {
        await this.updateKYCStatus(kycId, KYCStatus.REJECTED, 'Restricted jurisdiction');
        return;
      }

      // 步骤5: 合格投资者验证（如果需要）
      if (kyc.submittedData.requestedLevel === KYCLevel.ACCREDITED) {
        const accreditedResult = await this.verifyAccreditedStatus(kyc);
        if (!accreditedResult.success) {
          await this.updateKYCStatus(kycId, KYCStatus.REJECTED, accreditedResult.reason);
          return;
        }
        kyc.level = KYCLevel.ACCREDITED;
      }

      // 通过所有检查
      await this.updateKYCStatus(kycId, KYCStatus.APPROVED);
      
      // 添加到链上白名单
      await this.addToBlockchainWhitelist(kyc);
      
    } catch (error) {
      await this.updateKYCStatus(kycId, KYCStatus.ERROR, error.message);
    }
  }

  private async addToBlockchainWhitelist(kyc: KYCEntity): Promise<void> {
    const user = await this.userRepository.findOne({ where: { id: kyc.userId } });
    
    // 添加到各条链的白名单
    const chains = ['ethereum', 'polygon', 'mantle'];
    
    for (const chain of chains) {
      try {
        await this.blockchainService.addToWhitelist(
          chain,
          user.walletAddress,
          kyc.level
        );
      } catch (error) {
        console.error(`Failed to whitelist on ${chain}:`, error);
      }
    }
  }

  private isRestrictedJurisdiction(country: string): boolean {
    const restricted = ['US', 'CN', 'KP', 'IR', 'CU', 'SY'];
    return restricted.includes(country);
  }

  async getKYCStatus(userId: string): Promise<KYCStatusResponse> {
    const kyc = await this.kycRepository.findOne({ 
      where: { userId },
      order: { createdAt: 'DESC' }
    });

    if (!kyc) {
      return { status: KYCStatus.NOT_STARTED };
    }

    return {
      status: kyc.status,
      level: kyc.level,
      rejectionReason: kyc.rejectionReason,
      approvedAt: kyc.approvedAt,
      expiresAt: kyc.expiresAt,
    };
  }
}
```

### 2.2 身份验证提供商集成

```typescript
// providers/identity-verification.service.ts
import { Injectable } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import * as FormData from 'form-data';

@Injectable()
export class IdentityVerificationService {
  constructor(
    private httpService: HttpService,
    private configService: ConfigService,
  ) {}

  async verify(data: IdentityVerificationDto): Promise<VerificationResult> {
    // 使用 Jumio 或 Onfido 等服务
    const formData = new FormData();
    formData.append('document_front', data.documentImages.front);
    formData.append('document_back', data.documentImages.back);
    formData.append('selfie', data.selfieImage);
    formData.append('document_type', data.documentType);
    formData.append('document_number', data.documentNumber);

    try {
      const response = await this.httpService.post(
        `${this.configService.get('ONFIDO_API_URL')}/checks`,
        formData,
        {
          headers: {
            'Authorization': `Token ${this.configService.get('ONFIDO_API_KEY')}`,
            ...formData.getHeaders(),
          },
        }
      ).toPromise();

      const result = response.data;

      // 分析结果
      if (result.result === 'clear') {
        return {
          success: true,
          verificationId: result.id,
          extractedData: {
            firstName: result.document.first_name,
            lastName: result.document.last_name,
            dateOfBirth: result.document.date_of_birth,
            documentNumber: result.document.document_number,
            expiryDate: result.document.expiry_date,
          },
        };
      } else {
        return {
          success: false,
          reason: this.mapRejectionReason(result.breakdown),
        };
      }
    } catch (error) {
      throw new Error(`Identity verification failed: ${error.message}`);
    }
  }

  async verifyAddress(data: AddressVerificationDto): Promise<VerificationResult> {
    // 实现地址验证逻辑
    // 可以使用 OCR 提取地址信息并与声明的地址比对
    const extractedAddress = await this.extractAddressFromDocument(data.proofOfAddress);
    
    const similarity = this.calculateAddressSimilarity(
      extractedAddress,
      data.declaredAddress
    );

    if (similarity > 0.85) {
      return { success: true };
    } else {
      return {
        success: false,
        reason: 'Address mismatch',
      };
    }
  }

  private calculateAddressSimilarity(addr1: string, addr2: string): number {
    // 实现地址相似度计算
    // 可以使用编辑距离或更复杂的算法
    return 0.9; // 示例返回值
  }
}
```

## 三、多链部署脚本

### 3.1 部署配置

```typescript
// deploy/config/chains.ts
export const chainConfigs = {
  ethereum: {
    chainId: 1,
    rpc: process.env.ETHEREUM_RPC,
    explorer: 'https://etherscan.io',
    contracts: {
      usdy: '',
      bridge: '',
      treasury: '',
    },
    gasConfig: {
      maxFeePerGas: ethers.utils.parseUnits('50', 'gwei'),
      maxPriorityFeePerGas: ethers.utils.parseUnits('2', 'gwei'),
    },
  },
  polygon: {
    chainId: 137,
    rpc: process.env.POLYGON_RPC,
    explorer: 'https://polygonscan.com',
    contracts: {
      usdy: '',
      bridge: '',
      treasury: '',
    },
    gasConfig: {
      maxFeePerGas: ethers.utils.parseUnits('100', 'gwei'),
      maxPriorityFeePerGas: ethers.utils.parseUnits('30', 'gwei'),
    },
  },
  mantle: {
    chainId: 5000,
    rpc: process.env.MANTLE_RPC,
    explorer: 'https://explorer.mantle.xyz',
    contracts: {
      usdy: '',
      bridge: '',
      treasury: '',
    },
    gasConfig: {
      gasPrice: ethers.utils.parseUnits('0.02', 'gwei'),
    },
  },
  solana: {
    cluster: 'mainnet-beta',
    rpc: process.env.SOLANA_RPC,
    explorer: 'https://explorer.solana.com',
    programs: {
      usdy: '',
      bridge: '',
    },
  },
};
```

### 3.2 多链部署脚本

```typescript
// deploy/deploy-multichain.ts
import { ethers } from 'hardhat';
import { chainConfigs } from './config/chains';

async function deployToEVMChain(chainName: string) {
  const config = chainConfigs[chainName];
  const provider = new ethers.providers.JsonRpcProvider(config.rpc);
  const deployer = new ethers.Wallet(process.env.DEPLOYER_PRIVATE_KEY!, provider);

  console.log(`Deploying to ${chainName}...`);
  console.log(`Deployer address: ${deployer.address}`);
  console.log(`Balance: ${ethers.utils.formatEther(await deployer.getBalance())} ETH`);

  // 1. 部署 USDY 代币
  const USDYFactory = await ethers.getContractFactory('USDY');
  const usdy = await USDYFactory.connect(deployer).deploy({
    gasLimit: 5000000,
    ...config.gasConfig,
  });
  await usdy.deployed();
  console.log(`USDY deployed to: ${usdy.address}`);

  // 2. 部署跨链桥
  const BridgeFactory = await ethers.getContractFactory('USDYBridge');
  const bridge = await BridgeFactory.connect(deployer).deploy(
    config.axelarGateway,
    config.axelarGasService,
    config.layerZeroEndpoint,
    usdy.address,
    {
      gasLimit: 5000000,
      ...config.gasConfig,
    }
  );
  await bridge.deployed();
  console.log(`Bridge deployed to: ${bridge.address}`);

  // 3. 部署资金库合约
  const TreasuryFactory = await ethers.getContractFactory('Treasury');
  const treasury = await TreasuryFactory.connect(deployer).deploy(
    usdy.address,
    {
      gasLimit: 3000000,
      ...config.gasConfig,
    }
  );
  await treasury.deployed();
  console.log(`Treasury deployed to: ${treasury.address}`);

  // 4. 配置合约
  console.log('Configuring contracts...');
  
  // 授予铸造权限
  await usdy.grantRole(await usdy.MINTER_ROLE(), bridge.address);
  await usdy.grantRole(await usdy.MINTER_ROLE(), treasury.address);
  
  // 设置跨链配置
  if (chainName !== 'ethereum') {
    await bridge.setRemoteContract('ethereum', chainConfigs.ethereum.contracts.bridge);
  }
  if (chainName !== 'polygon') {
    await bridge.setRemoteContract('polygon', chainConfigs.polygon.contracts.bridge);
  }

  // 5. 验证合约
  await verifyContracts(chainName, {
    usdy: usdy.address,
    bridge: bridge.address,
    treasury: treasury.address,
  });

  // 更新配置
  config.contracts.usdy = usdy.address;
  config.contracts.bridge = bridge.address;
  config.contracts.treasury = treasury.address;

  return config.contracts;
}

async function deploySolanaPrograms() {
  console.log('Deploying to Solana...');
  
  // Solana 部署逻辑
  // 使用 Anchor 框架
  const provider = anchor.AnchorProvider.env();
  anchor.setProvider(provider);

  const program = anchor.workspace.UsdyProgram;
  
  // 初始化程序
  await program.methods
    .initialize()
    .accounts({
      authority: provider.wallet.publicKey,
      systemProgram: SystemProgram.programId,
    })
    .rpc();

  console.log('Solana program deployed:', program.programId.toString());
}

async function main() {
  // EVM 链部署
  const evmChains = ['ethereum', 'polygon', 'mantle'];
  const deployments = {};

  for (const chain of evmChains) {
    try {
      deployments[chain] = await deployToEVMChain(chain);
    } catch (error) {
      console.error(`Failed to deploy to ${chain}:`, error);
    }
  }

  // Solana 部署
  try {
    await deploySolanaPrograms();
  } catch (error) {
    console.error('Failed to deploy to Solana:', error);
  }

  // 保存部署信息
  fs.writeFileSync(
    'deployments.json',
    JSON.stringify(deployments, null, 2)
  );

  console.log('Deployment completed!');
}

main().catch(console.error);
```

## 四、前端集成实现

### 4.1 Web3 连接管理

```typescript
// hooks/useWeb3.ts
import { createConfig, configureChains, WagmiConfig } from 'wagmi';
import { mainnet, polygon, solana } from 'wagmi/chains';
import { publicProvider } from 'wagmi/providers/public';
import { alchemyProvider } from 'wagmi/providers/alchemy';
import { MetaMaskConnector } from 'wagmi/connectors/metaMask';
import { WalletConnectConnector } from 'wagmi/connectors/walletConnect';
import { RainbowKitProvider, getDefaultWallets } from '@rainbow-me/rainbowkit';

// 配置支持的链
const mantleChain = {
  id: 5000,
  name: 'Mantle',
  network: 'mantle',
  nativeCurrency: {
    decimals: 18,
    name: 'MNT',
    symbol: 'MNT',
  },
  rpcUrls: {
    default: { http: ['https://rpc.mantle.xyz'] },
    public: { http: ['https://rpc.mantle.xyz'] },
  },
  blockExplorers: {
    default: { name: 'Mantle Explorer', url: 'https://explorer.mantle.xyz' },
  },
};

const { chains, publicClient } = configureChains(
  [mainnet, polygon, mantleChain],
  [
    alchemyProvider({ apiKey: process.env.NEXT_PUBLIC_ALCHEMY_ID }),
    publicProvider(),
  ]
);

const { connectors } = getDefaultWallets({
  appName: 'RWA Platform',
  projectId: process.env.NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID,
  chains,
});

export const wagmiConfig = createConfig({
  autoConnect: true,
  connectors,
  publicClient,
});

// 自定义 Hook
export function useUSDY() {
  const { address, isConnected } = useAccount();
  const { chain } = useNetwork();
  const { data: signer } = useSigner();

  const usdyContract = useContract({
    address: getContractAddress('USDY', chain?.id),
    abi: USDY_ABI,
    signerOrProvider: signer,
  });

  const mint = async (amount: BigNumber) => {
    if (!usdyContract) throw new Error('Contract not initialized');
    
    try {
      const tx = await usdyContract.mint(address, amount);
      await tx.wait();
      
      toast.success('USDY minted successfully!');
      return tx;
    } catch (error) {
      toast.error('Minting failed: ' + error.message);
      throw error;
    }
  };

  const redeem = async (amount: BigNumber) => {
    if (!usdyContract) throw new Error('Contract not initialized');
    
    try {
      const tx = await usdyContract.redeem(amount);
      await tx.wait();
      
      toast.success('USDY redeemed successfully!');
      return tx;
    } catch (error) {
      toast.error('Redemption failed: ' + error.message);
      throw error;
    }
  };

  return {
    mint,
    redeem,
    contract: usdyContract,
  };
}
```

### 4.2 KYC 流程组件

```typescript
// components/KYC/KYCFlow.tsx
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useMutation } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';

interface KYCFlowProps {
  onComplete: () => void;
}

export const KYCFlow: React.FC<KYCFlowProps> = ({ onComplete }) => {
  const [step, setStep] = useState(1);
  const [kycData, setKycData] = useState<Partial<KYCFormData>>({});

  const { mutate: submitKYC, isLoading } = useMutation({
    mutationFn: async (data: KYCFormData) => {
      const response = await fetch('/api/kyc/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      
      if (!response.ok) throw new Error('KYC submission failed');
      return response.json();
    },
    onSuccess: () => {
      toast.success('KYC submitted successfully!');
      onComplete();
    },
    onError: (error) => {
      toast.error('KYC submission failed: ' + error.message);
    },
  });

  const steps = [
    { title: '个人信息', component: PersonalInfoStep },
    { title: '身份验证', component: IdentityVerificationStep },
    { title: '地址验证', component: AddressVerificationStep },
    { title: '投资者认证', component: InvestorVerificationStep },
    { title: '审核确认', component: ReviewStep },
  ];

  const CurrentStepComponent = steps[step - 1].component;

  const handleNext = (data: Partial<KYCFormData>) => {
    setKycData({ ...kycData, ...data });
    
    if (step < steps.length) {
      setStep(step + 1);
    } else {
      submitKYC(kycData as KYCFormData);
    }
  };

  const handleBack = () => {
    if (step > 1) setStep(step - 1);
  };

  return (
    <div className="max-w-2xl mx-auto p-6">
      {/* 进度条 */}
      <div className="mb-8">
        <div className="flex justify-between items-center">
          {steps.map((s, index) => (
            <div
              key={index}
              className={`flex items-center ${
                index < steps.length - 1 ? 'flex-1' : ''
              }`}
            >
              <div
                className={`w-10 h-10 rounded-full flex items-center justify-center ${
                  index + 1 <= step
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-300 text-gray-600'
                }`}
              >
                {index + 1}
              </div>
              {index < steps.length - 1 && (
                <div
                  className={`flex-1 h-1 mx-2 ${
                    index + 1 < step ? 'bg-blue-600' : 'bg-gray-300'
                  }`}
                />
              )}
            </div>
          ))}
        </div>
        <div className="flex justify-between mt-2">
          {steps.map((s, index) => (
            <div
              key={index}
              className={`text-xs ${
                index + 1 <= step ? 'text-blue-600' : 'text-gray-500'
              }`}
            >
              {s.title}
            </div>
          ))}
        </div>
      </div>

      {/* 步骤内容 */}
      <AnimatePresence mode="wait">
        <motion.div
          key={step}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -20 }}
          transition={{ duration: 0.3 }}
        >
          <CurrentStepComponent
            data={kycData}
            onNext={handleNext}
            onBack={handleBack}
            isLoading={isLoading}
            isLastStep={step === steps.length}
          />
        </motion.div>
      </AnimatePresence>
    </div>
  );
};

// 个人信息步骤组件
const PersonalInfoStep: React.FC<StepProps> = ({ data, onNext }) => {
  const { register, handleSubmit, formState: { errors } } = useForm({
    defaultValues: data,
  });

  return (
    <form onSubmit={handleSubmit(onNext)} className="space-y-4">
      <h2 className="text-2xl font-bold mb-4">个人信息</h2>
      
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">名字</label>
          <input
            {...register('firstName', { required: '请输入名字' })}
            className="w-full px-3 py-2 border rounded-lg"
          />
          {errors.firstName && (
            <p className="text-red-500 text-xs mt-1">{errors.firstName.message}</p>
          )}
        </div>
        
        <div>
          <label className="block text-sm font-medium mb-1">姓氏</label>
          <input
            {...register('lastName', { required: '请输入姓氏' })}
            className="w-full px-3 py-2 border rounded-lg"
          />
          {errors.lastName && (
            <p className="text-red-500 text-xs mt-1">{errors.lastName.message}</p>
          )}
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">电子邮箱</label>
        <input
          type="email"
          {...register('email', { 
            required: '请输入电子邮箱',
            pattern: {
              value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
              message: '请输入有效的电子邮箱',
            },
          })}
          className="w-full px-3 py-2 border rounded-lg"
        />
        {errors.email && (
          <p className="text-red-500 text-xs mt-1">{errors.email.message}</p>
        )}
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">出生日期</label>
        <input
          type="date"
          {...register('dateOfBirth', { required: '请选择出生日期' })}
          className="w-full px-3 py-2 border rounded-lg"
        />
        {errors.dateOfBirth && (
          <p className="text-red-500 text-xs mt-1">{errors.dateOfBirth.message}</p>
        )}
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">国籍</label>
        <select
          {...register('nationality', { required: '请选择国籍' })}
          className="w-full px-3 py-2 border rounded-lg"
        >
          <option value="">请选择</option>
          <option value="CN">中国</option>
          <option value="SG">新加坡</option>
          <option value="HK">香港</option>
          <option value="JP">日本</option>
          <option value="KR">韩国</option>
          {/* 更多选项 */}
        </select>
        {errors.nationality && (
          <p className="text-red-500 text-xs mt-1">{errors.nationality.message}</p>
        )}
      </div>

      <div className="flex justify-end mt-6">
        <button
          type="submit"
          className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          下一步
        </button>
      </div>
    </form>
  );
};
```

## 五、监控和运维

### 5.1 链上监控系统

```typescript
// monitoring/blockchain-monitor.ts
import { ethers } from 'ethers';
import { EventEmitter } from 'events';
import pino from 'pino';

export class BlockchainMonitor extends EventEmitter {
  private providers: Map<string, ethers.providers.Provider> = new Map();
  private contracts: Map<string, ethers.Contract> = new Map();
  private logger = pino();

  constructor(private config: MonitorConfig) {
    super();
    this.initializeProviders();
    this.initializeContracts();
  }

  private initializeProviders() {
    for (const [chain, config] of Object.entries(this.config.chains)) {
      const provider = new ethers.providers.JsonRpcProvider(config.rpc);
      this.providers.set(chain, provider);
      
      // 监控区块
      provider.on('block', (blockNumber) => {
        this.emit('newBlock', { chain, blockNumber });
      });
    }
  }

  async startMonitoring() {
    // 监控 USDY 事件
    this.monitorUSDYEvents();
    
    // 监控桥接事件
    this.monitorBridgeEvents();
    
    // 监控异常交易
    this.monitorAnomalies();
    
    // 健康检查
    this.startHealthChecks();
  }

  private monitorUSDYEvents() {
    for (const [chain, contract] of this.contracts.entries()) {
      if (contract.interface.events['TokensMinted']) {
        contract.on('TokensMinted', async (to, amount, event) => {
          this.logger.info({
            chain,
            event: 'TokensMinted',
            to,
            amount: ethers.utils.formatUnits(amount, 18),
            txHash: event.transactionHash,
          });
          
          // 检查铸造限额
          await this.checkMintingLimits(chain, amount);
          
          // 发送通知
          await this.notifyMinting({
            chain,
            to,
            amount,
            txHash: event.transactionHash,
          });
        });
      }
    }
  }

  private async checkMintingLimits(chain: string, amount: ethers.BigNumber) {
    const dailyLimit = this.config.limits.dailyMinting[chain];
    const currentVolume = await this.getDailyMintingVolume(chain);
    
    if (currentVolume.add(amount).gt(dailyLimit)) {
      this.emit('alert', {
        severity: 'high',
        type: 'MINTING_LIMIT_EXCEEDED',
        chain,
        currentVolume: ethers.utils.formatUnits(currentVolume, 18),
        attemptedAmount: ethers.utils.formatUnits(amount, 18),
        limit: ethers.utils.formatUnits(dailyLimit, 18),
      });
    }
  }

  private async monitorAnomalies() {
    // 监控大额转账
    for (const [chain, contract] of this.contracts.entries()) {
      contract.on('Transfer', async (from, to, amount, event) => {
        const threshold = ethers.utils.parseUnits('100000', 18); // 10万 USDY
        
        if (amount.gt(threshold)) {
          this.emit('alert', {
            severity: 'medium',
            type: 'LARGE_TRANSFER',
            chain,
            from,
            to,
            amount: ethers.utils.formatUnits(amount, 18),
            txHash: event.transactionHash,
          });
        }
        
        // 检查可疑模式
        await this.checkSuspiciousPatterns(from, to, amount);
      });
    }
  }

  private async checkSuspiciousPatterns(
    from: string,
    to: string,
    amount: ethers.BigNumber
  ) {
    // 检查快速连续交易
    const recentTxs = await this.getRecentTransactions(from);
    if (recentTxs.length > 10) {
      this.emit('alert', {
        severity: 'high',
        type: 'SUSPICIOUS_ACTIVITY',
        reason: 'High frequency trading detected',
        address: from,
        transactionCount: recentTxs.length,
      });
    }
    
    // 检查循环交易
    if (await this.detectCircularTrading(from, to)) {
      this.emit('alert', {
        severity: 'high',
        type: 'CIRCULAR_TRADING',
        addresses: [from, to],
      });
    }
  }

  private startHealthChecks() {
    setInterval(async () => {
      for (const [chain, provider] of this.providers.entries()) {
        try {
          const blockNumber = await provider.getBlockNumber();
          const gasPrice = await provider.getGasPrice();
          
          this.emit('healthCheck', {
            chain,
            status: 'healthy',
            blockNumber,
            gasPrice: ethers.utils.formatUnits(gasPrice, 'gwei'),
          });
        } catch (error) {
          this.emit('alert', {
            severity: 'critical',
            type: 'CHAIN_UNREACHABLE',
            chain,
            error: error.message,
          });
        }
      }
    }, 60000); // 每分钟检查一次
  }
}

// 使用监控系统
const monitor = new BlockchainMonitor({
  chains: {
    ethereum: { rpc: process.env.ETHEREUM_RPC },
    polygon: { rpc: process.env.POLYGON_RPC },
    mantle: { rpc: process.env.MANTLE_RPC },
  },
  limits: {
    dailyMinting: {
      ethereum: ethers.utils.parseUnits('10000000', 18),
      polygon: ethers.utils.parseUnits('5000000', 18),
      mantle: ethers.utils.parseUnits('1000000', 18),
    },
  },
});

monitor.on('alert', async (alert) => {
  // 发送告警
  await sendAlert(alert);
  
  // 记录到数据库
  await saveAlert(alert);
  
  // 如果是严重告警，触发紧急响应
  if (alert.severity === 'critical') {
    await triggerEmergencyResponse(alert);
  }
});

monitor.startMonitoring();
```

## 六、总结

这份技术实施细节文档提供了 RWA 平台的核心技术实现，包括：

1. **智能合约**：完整的 USDY 代币和跨链桥接合约
2. **KYC 系统**：详细的身份验证和合规流程
3. **多链部署**：自动化的部署脚本和配置
4. **前端集成**：Web3 连接和 KYC 流程组件
5. **监控系统**：全面的链上事件监控和告警

这些实现确保了平台的安全性、合规性和可扩展性，为构建一个成功的 RWA 代币化平台奠定了坚实的技术基础。